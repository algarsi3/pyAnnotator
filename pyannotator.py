#!/usr/bin/env python3

import typer
import inquirer
import asyncio
import traceback
import time
import pandas as pd

from typing import List, Optional
from typing_extensions import Annotated
from pathlib import Path

from src import variant_file as vf_utils
from src.annotation import annotate_variant_file
from src.database import register_database_source, get_all_sources, delete_all_sources, process_and_store_database
from src.file import get_columns_from_file, get_complete_file_format
from src.database_selector import resolve_databases, select_single_database
from src.variant_file_selector import resolve_variant_file
from src.transcripts import get_ensembl_transcripts
from src.utils.prisma.transcript import TranscriptCRUD

from src.definitions import (
    SEPARATOR_CHOICES,
    LOCAL_DIRS,
    TRANSCRIPT_BULK_CHUNK_SIZE,
    TRANSCRIPT_BULK_THRESHOLD,
    DelphiAssembly,
    DelphiJoinType
)

app = typer.Typer()

@app.command()
def annotate(
    variant_file_name: Annotated[str, typer.Option("--variant-file", "-v", help="Name of the variant file to annotate")] = None,
    databases: Annotated[List[str], typer.Option("--database", "-d", help="Annotation databases to use (multiple allowed)")] = None,
    interactive: Annotated[bool, typer.Option("--interactive", "-i", help="Interactive selection mode for variant file and databases")] = False,
    output_file: Annotated[Path, typer.Option("--output", "-o", help="Path to save the annotated output file")] = None,
):
    """
    Annotate a preprocessed variant file using selected databases.
    
    Workflow:
    1. Select a preprocessed variant file
    2. Select annotation databases compatible with the variant file's assembly
    3. Apply custom joins with selected annotation databases
    4. Save annotated output
    
    Note: The variant file must be loaded first using 'load-variant-file' command.
    The assembly is automatically determined from the loaded variant file.
    """
    typer.echo("🔬 Starting annotation workflow...")
    
    try:
        # Resolve variant file
        # typer.echo("📂 Resolving variant file...")
        variant_file = asyncio.run(resolve_variant_file(
            variant_file_name=variant_file_name,
            assembly=None,
            interactive=interactive or not variant_file_name
        ))
        
        if not variant_file:
            typer.echo("❌ No variant file available or selected for annotation.")
            raise typer.Exit(1)

        typer.echo(f"📂 Selected variant file: {variant_file.name} (Assembly: {variant_file.assembly})")

        # Resolve databases
        # typer.echo("🗄️  Resolving annotation databases...")
        selected_sources = asyncio.run(resolve_databases(
            database_names=databases,
            assembly=variant_file.assembly,
            interactive=interactive or not databases
        ))
        
        if not selected_sources:
            typer.echo("⚠️  No databases selected. Aborting")
            raise typer.Exit(1)
        else:
            typer.echo(f"🗄️ Using {len(selected_sources)} database(s) for annotation:")
            for source in selected_sources:
                typer.echo(f"   • {source.name} ({source.assembly})")
        
        # Perform annotation using the business logic function
        typer.echo("🔗 Annotating variant file...")
        annotation_start = time.perf_counter()
        annotated_df = annotate_variant_file(
            variant_file_path=Path(variant_file.path),
            sources_list=selected_sources
        )
        annotation_duration = time.perf_counter() - annotation_start
        typer.echo(f"⏱️ Annotation completed in {annotation_duration:.2f} seconds ({len(annotated_df)} rows)")
        
        # Save output
        cwd_path = Path.cwd()
        output_path = output_file if output_file else cwd_path / f"{variant_file.name}.annotated.tsv"

        # typer.echo(f"💾 Saving annotated output...")
        annotated_df.to_csv(output_path, sep="\t", index=False)
        typer.echo(f"💾 Output saved to: {output_path}")

        typer.echo("✅ Annotation process completed successfully.")
        
    except Exception as e:
        typer.echo(f"❌ Error during annotation: {e}")
        typer.Exit(1)
        raise e


@app.command()
def load_database(
        path : Annotated[Path, typer.Argument(help="Path to the file to load")],
        # exists=True, readable=True, dir_okay=False, resolve_path=True,
        name: Annotated[str, typer.Option("--name", "-n", help="Name of the database")] = None,
        assembly: Annotated[DelphiAssembly, typer.Option("--assembly", "-a", help="Assembly of the database")] = None,
        separator: Annotated[str, typer.Option("--separator", "-s", help="Separator of the database")] = None,
        join_type: Annotated[DelphiJoinType, typer.Option("--join-type", "-t", help="Join type of the database")] = None,
        join_columns: Annotated[Optional[List[str]], typer.Option("--join-column", "-c", help="Columns of the database")] = None,
    ):
    """Load a database interactively or by name."""

    try:
        # Step 1: Validate arguments and collect input
        typer.echo("🔍 Validating arguments and collecting input...")
        # typer.echo(f"ℹ️  Loading file {path}")

        file_format = get_complete_file_format(path)

        # Validate file format
        supported_formats = ['.csv', '.tsv', '.parquet', '.vcf', '.vcf.gz']
        if file_format not in supported_formats:
            typer.echo(f"❌ Error: Unsupported file format '{file_format}'. Supported formats: {supported_formats}")
            raise typer.Exit(1)

        # Collect missing parameters interactively

        ## Name
        if not name:
            name = typer.prompt("Please enter a name for the database")
        
        # Check for duplicates
        existing_sources = asyncio.run(get_all_sources())
        
        # Check if name already exists
        if any(s.name == name for s in existing_sources):
            typer.echo(f"❌ Error: A database with name '{name}' already exists. Please choose a unique name.")
            raise typer.Exit(1)
            
        # Check if the input file is already a registered database file
        # This prevents loading an existing database parquet file as a new database
        input_abs_path = path.resolve()
        if any(Path(s.path).resolve() == input_abs_path for s in existing_sources):
            typer.echo(f"❌ Error: The file '{path}' is already registered as a database.")
            raise typer.Exit(1)
        
        ## Assembly
        if assembly:
            if isinstance(assembly, DelphiAssembly):
                assembly = assembly.value
        else:
            assembly = inquirer.list_input("Please select an assembly for the database:", choices=DelphiAssembly.list())

        ## Separator
        if not separator and file_format in ['.csv', '.tsv']:
            separator = inquirer.list_input("Please select a separator for the database:", choices=SEPARATOR_CHOICES)
        
        # Get columns from file
        try:
            columns = get_columns_from_file(path, separator)
            typer.echo(f"✅ Found {len(columns)} columns in the file")
        except Exception as e:
            typer.echo(f"❌ Error reading file columns: {e}")
            raise typer.Exit(1)

        ## Join Columns
        if join_columns and set(join_columns).issubset(set(columns)):
            # Use provided join columns if they are valid
            typer.echo(f"✅ Using provided join columns: {join_columns}")
        else:
            if join_columns and not set(join_columns).issubset(set(columns)):
                typer.echo(f"⚠️  Some provided join columns are not found in the file. Available columns: {columns}")
            
            join_columns = select_join_columns_workflow(columns)
            typer.echo(f"✅ Selected join columns: {join_columns}")
        
        ## Join Type
        if join_type:
            if isinstance(join_type, DelphiJoinType):
                join_type = join_type.value
        else:
            join_type = inquirer.list_input("Please select a join type for the database:", choices=DelphiJoinType.list())

        # Step 2 & 3: Process and store file
        typer.echo("🔄 Processing and storing file...")
        
        try:
            processing_start = time.perf_counter()
            source_object = process_and_store_database(path, name, assembly, join_columns, join_type, separator=separator)
            processing_duration = time.perf_counter() - processing_start
            relative_path = Path(source_object.path).relative_to(LOCAL_DIRS['data'])
            typer.echo(f"✅ File processed and stored as Parquet at: {relative_path}")
            typer.echo(f"⏱️ Processing completed in {processing_duration:.2f} seconds")
            
        except Exception as e:
            typer.echo(f"❌ Error processing file: {e}")
            # more specific error logging
            traceback.print_exc()
            raise typer.Exit(1)

        # Step 4: Register in database
        typer.echo("🗄️  Registering database source...")
        
        try:
            database_id = asyncio.run(register_database_source(
                name=source_object.name,
                parquet_path=source_object.path,
                assembly=source_object.assembly,
                join_type=source_object.join_type,
                join_column=source_object.join_column,
            ))
            typer.echo("✅ Database source registered successfully")
        except Exception as e:
            typer.echo(f"❌ Error registering database source: {e}")
            traceback.print_exc()
            raise typer.Exit(1)
        
        # Summary
        # typer.echo("\n📋 Summary:")
        typer.echo("📋 Database details:")
        typer.echo(f"      - Path: {relative_path}")
        typer.echo(f"      - Name: {source_object.name}")
        typer.echo(f"      - Assembly: {source_object.assembly}")
        typer.echo(f"      - Join Type: {source_object.join_type}")
        typer.echo(f"      - Join Column: {source_object.join_column}")

        typer.echo("\n🎉 Database loaded successfully!")

    except Exception as e:
        if not isinstance(e, typer.Exit):
            typer.echo(f"❌ Unexpected error: {e}")
            raise typer.Exit(1)
        else:
            raise
    

@app.command()
def select_database():
    """Select a database interactively."""
    try:
        selected_source = asyncio.run(select_single_database())
        
        if not selected_source:
            typer.echo("No databases found. Use 'load-database' command to add one.")
            return
        
        typer.echo("\n📋 Selected Database:")
        typer.echo(f"   Name: {selected_source.name}")
        typer.echo(f"   Assembly: {selected_source.assembly}")
        typer.echo(f"   Join Type: {selected_source.join_type}")
        typer.echo(f"   Join Columns: {selected_source.join_column}")
        typer.echo(f"   Path: {selected_source.path}")
        # typer.echo(f"   ID: {selected_source.id}")
        
    except Exception as e:
        typer.echo(f"❌ Error selecting database: {e}")
        raise typer.Exit(1)

@app.command()
def select_databases(
    assembly: Annotated[DelphiAssembly, typer.Option("--assembly", "-a", help="Filter by assembly")] = None,
):
    """Select multiple databases interactively."""
    try:
        assembly_value = assembly.value if assembly else None
        selected_sources = asyncio.run(resolve_databases(
            assembly=assembly_value,
            interactive=True
        ))
        
        if not selected_sources:
            typer.echo("No databases found or selected.")
            return
        
        typer.echo(f"\n📋 Selected {len(selected_sources)} Database(s):")
        for i, source in enumerate(selected_sources, 1):
            typer.echo(f"   {i}. {source.name} ({source.assembly}) - {source.join_type} join")
            typer.echo(f"      Path: {source.path}")
            typer.echo(f"      Join Column: {source.join_column}")
            typer.echo()
        
    except Exception as e:
        typer.echo(f"❌ Error selecting databases: {e}")
        raise typer.Exit(1)

@app.command()
def list_databases():
    """List available databases."""
    try:
        sources = asyncio.run(get_all_sources())
        if not sources:
            typer.echo("No databases found.")
        else:
            typer.echo(f"Available databases ({len(sources)}):")
            for source in sources:
                typer.echo(f"  • {source.name} ({source.assembly}) - {source.join_type} join")
                typer.echo(f"    Path: {source.path}")
                typer.echo(f"    Join column: {source.join_column}")
                typer.echo()
    except Exception as e:
        typer.echo(f"❌ Error listing databases: {e}")
        raise typer.Exit(1)

@app.command()
def delete_all_databases():
    """Delete all databases from the system."""
    
    # Ask for confirmation
    confirmation = inquirer.confirm("⚠️  Are you sure you want to delete ALL databases? This action cannot be undone.")
    
    if not confirmation:
        typer.echo("❌ Operation cancelled.")
        return
    
    # Double confirmation for safety
    double_confirmation = inquirer.confirm("🚨 This will permanently delete ALL database sources. Are you absolutely sure?")
    
    if not double_confirmation:
        typer.echo("❌ Operation cancelled.")
        return
    
    try:
        # Import the delete function
        typer.echo("🗑️  Deleting all database sources...")
        
        # Delete all sources
        deleted_count = asyncio.run(delete_all_sources())
        
        if deleted_count > 0:
            typer.echo(f"✅ Successfully deleted {deleted_count} database source(s).")
        else:
            typer.echo("ℹ️  No database sources found to delete.")
            
    except Exception as e:
        typer.echo(f"❌ Error deleting database sources: {e}")
        raise typer.Exit(1)


@app.command()
def load_variant_file(
    path: Annotated[Path, typer.Argument(help="Path to the variant file to load",
                                         exists=True, readable=True, dir_okay=False, resolve_path=True)],
    name: Annotated[str, typer.Option("--name", "-n", help="Name of the variant file")] = None,
    assembly: Annotated[DelphiAssembly, typer.Option("--assembly", "-a", help="Assembly of the variant file")] = None,
    snpeff: Annotated[Optional[bool], typer.Option("--snpeff/--no-snpeff", help="Run SnpEff annotation before indexing VCF files")] = None,
    output_dir: Annotated[Path, typer.Option("--output-dir", "-o", help="Directory to save processed variant file")] = None,
):
    """
    Load and process a variant file.
    
    Workflow:
    1. Read the file and process it
    2. Annotate with SnpEff and parse VCF (if VCF file)
    3. Compute composed columns from presets
    4. Save to disk
    5. Register in database
    """

    try:
        # Step 1: Validate arguments and collect input
        typer.echo("🔍 Validating arguments...")

        file_format = get_complete_file_format(path)
        
        # Validate file format
        supported_formats = ['.csv', '.tsv', '.parquet', '.vcf', '.vcf.gz']
        if file_format not in supported_formats:
            typer.echo(f"❌ Error: Unsupported file format '{file_format}'. Supported formats: {supported_formats}")
            raise typer.Exit(1)

        run_snpeff = True if snpeff is None else snpeff

        if run_snpeff and file_format not in ['.vcf', '.vcf.gz']:
            if snpeff is True:
                typer.echo("ℹ️  SnpEff annotation is only supported for VCF files. Ignoring the request.")
            run_snpeff = False

        # Collect missing parameters interactively
        if not name:
            name = typer.prompt("Please enter a name for the variant file")
        
        if assembly:
            if isinstance(assembly, DelphiAssembly):
                assembly = assembly.value
        else:
            assembly = inquirer.list_input("Please select an assembly for the variant file:", choices=DelphiAssembly.list())

        # Step 2: Load and process variant file
        typer.echo("📖 Loading and processing variant file...")
        
        processing_start = time.perf_counter()
        variant_df = vf_utils.load_and_process_variant_file(
            path,
            assembly,
            run_snpeff=run_snpeff
        )
        processing_duration = time.perf_counter() - processing_start
        
        typer.echo(f"✅ Processed {len(variant_df)} rows with {len(variant_df.columns)} columns")
        typer.echo(f"⏱️ Processing completed in {processing_duration:.2f} seconds")

        # Step 3: Determine output path and save
        typer.echo("💾 Saving processed variant file...")
        
        if output_dir is None:
            output_dir = LOCAL_DIRS["variant_files"]
        
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / f"{name}.parquet"
        
        vf_utils.save_variant_file(variant_df, output_path, file_format=".parquet")
        
        relative_path = output_path.relative_to(Path.cwd()) if output_path.is_relative_to(Path.cwd()) else output_path

        # Step 4: Register in database
        typer.echo("🗄️  Registering variant file...")
        
        try:
            variant_file_id = asyncio.run(vf_utils.register_variant_file(
                name=name,
                file_path=relative_path,
                assembly=assembly
            ))
            typer.echo("✅ Variant file registered successfully")
        except Exception as e:
            typer.echo(f"❌ Error registering variant file: {e}")
            traceback.print_exc()
            raise typer.Exit(1)
        
        # Summary
        typer.echo("📋 Variant file details:")
        # typer.echo(f"   - ID: {variant_file_id}")
        typer.echo(f"   - Name: {name}")
        typer.echo(f"   - Path: {relative_path}")
        typer.echo(f"   - Assembly: {assembly}")
        typer.echo(f"   - Rows: {len(variant_df)}")
        typer.echo(f"   - Columns: {len(variant_df.columns)}")

        typer.echo("\n🎉 Variant file loaded and registered successfully!")

    except Exception as e:
        if not isinstance(e, typer.Exit):
            typer.echo(f"❌ Unexpected error: {e}")
            # traceback.print_exc()
            raise typer.Exit(1)
        else:
            raise


@app.command()
def list_variant_files():
    """List all registered variant files."""
    try:
        variant_files = asyncio.run(vf_utils.get_all_variant_files())
        if not variant_files:
            typer.echo("No variant files found.")
        else:
            typer.echo(f"Registered variant files ({len(variant_files)}):")
            for vf in variant_files:
                typer.echo(f"  • {vf.name} ({vf.assembly})")
                # typer.echo(f"    Path: {vf.path}")
                typer.echo()
    except Exception as e:
        typer.echo(f"❌ Error listing variant files: {e}")
        raise typer.Exit(1)


@app.command()
def delete_variant_file(
    name: Annotated[str, typer.Option("--name", "-n", help="Name of the variant file to delete")] = None,
):
    """Delete a variant file from the system."""
    try:
        if not name:
            # Interactive selection
            variant_files = asyncio.run(vf_utils.get_all_variant_files())
            if not variant_files:
                typer.echo("No variant files found.")
                return
            
            choices = [(f"{vf.name} ({vf.assembly})", vf) for vf in variant_files]
            selected_vf = inquirer.list_input("Select a variant file to delete:", choices=choices)
        else:
            # Get all files and filter by name
            all_variant_files = asyncio.run(vf_utils.get_all_variant_files())
            matching_files = [vf for vf in all_variant_files if vf.name == name]
            
            if not matching_files:
                typer.echo(f"Variant file '{name}' not found.")
                return
            selected_vf = matching_files[0]
        
        # Confirmation
        confirmation = inquirer.confirm(f"⚠️  Delete variant file '{selected_vf.name}'? This action cannot be undone.")
        if not confirmation:
            typer.echo("❌ Operation cancelled.")
            return
        
        # Delete
        deleted_vf = asyncio.run(vf_utils.delete_variant_file(selected_vf.id))
        deleted_vf_path = Path(deleted_vf.path)

        if deleted_vf_path.exists():
            deleted_vf_path.unlink()
            typer.echo(f"🗑️  Deleted file from disk: {deleted_vf.path}")
    
        typer.echo(f"✅ Variant file '{selected_vf.name}' deleted successfully.")
        
    except Exception as e:
        typer.echo(f"❌ Error deleting variant file: {e}")
        raise typer.Exit(1)


def select_join_columns_workflow(available_columns):
    """
    Complete workflow for selecting join columns with preset support.
    
    Workflow:
    1. Check for compatible presets
    2. If presets available: offer preset selection + custom option
    3. If preset selected: use preset columns and skip custom selection
    4. If no presets or custom selected: use manual column selection
    
    Args:
        available_columns (list): List of column names available in the file
        
    Returns:
        list: Selected join columns
    """
    from src.presets import get_compatible_presets, get_preset_columns

    # Step 1: Check for compatible presets
    compatible_presets = get_compatible_presets(available_columns)
    
    # Step 2: If presets are available, offer them
    if compatible_presets:
        typer.echo(f"✨ Found {len(compatible_presets)} compatible preset(s) for your file columns")
        
        # Add custom option to the choices
        preset_choices = compatible_presets + ["Custom selection (manual)"]
        
        selected_option = inquirer.list_input(
            "Would you like to use a preset or select columns manually?",
            choices=preset_choices
        )
        
        # Step 3: If preset selected, use it and skip custom selection
        if selected_option != "Custom selection (manual)":
            selected_columns = get_preset_columns(selected_option)
            typer.echo(f"✅ Using preset \n\t• {selected_option} ->: {selected_columns}")
            return selected_columns
    
    # Step 4: Custom selection (either no presets available or user chose custom)
    if not compatible_presets:
        typer.echo("🔎 No compatible presets found for your file columns. Using custom selection.")
    
    typer.echo('ℹ️  Instructions: → to select, ← to deselect, Enter to finish')
    while True:
        join_columns = inquirer.checkbox(
            "Please select join columns for the database:",
            choices=available_columns,
        )
        if not join_columns:
            typer.echo("⚠️  At least one join column must be selected")
        else:
            break
    
    return join_columns


@app.command()
def load_transcripts(
    force: Annotated[bool, typer.Option("--force", "-f", help="Force reload even if transcripts already exist")] = False,
):
    """Fetch transcript names from Ensembl and store them in the database."""
    
    async def _load_transcripts_async():
        transcript_crud = TranscriptCRUD()
        try:
            # Check if transcripts already exist
            if not force:
                existing_count = len(await transcript_crud.get_all())
                if existing_count > 0:
                    typer.echo(f"📋 Found {existing_count} transcripts already in database.")
                    if not typer.confirm("Do you want to fetch and add more transcripts?"):
                        typer.echo("✅ Operation cancelled.")
                        return
            
            typer.echo("🔍 Fetching transcript names from Ensembl (this may take a while)...")
            
            # Fetch transcripts from Ensembl
            transcript_names = get_ensembl_transcripts()
            
            if not transcript_names:
                typer.echo("❌ No transcripts found from Ensembl.")
                return
            
            typer.echo(f"📥 Found {len(transcript_names)} transcript names from Ensembl.")
            
            if len(transcript_names) > TRANSCRIPT_BULK_THRESHOLD:
                typer.echo("⚡ Large dataset detected - using optimized chunked processing...")
                typer.echo(f"⚙️  Configuration: {len(transcript_names)} transcripts, chunks of {TRANSCRIPT_BULK_CHUNK_SIZE}")
                typer.echo("💡 This may take several minutes. You can adjust TRANSCRIPT_BULK_CHUNK_SIZE in .env for different performance")
            
            typer.echo("💾 Storing transcripts in database...")
            
            # Store in database using bulk operation with progress
            try:
                await transcript_crud.bulk_store(transcript_names)
                typer.echo("✅ Bulk storage completed successfully.")
            except Exception as store_error:
                typer.echo(f"⚠️  Bulk storage encountered issues: {store_error}")
                typer.echo("This is often due to duplicate transcripts, which is normal.")
            
            # Get final count
            final_count = len(await transcript_crud.get_all())
            typer.echo(f"✅ Successfully processed transcripts. Total transcripts in database: {final_count}")
            
        except Exception as e:
            typer.echo(f"❌ Error loading transcripts: {e}")
            typer.echo("💡 This might be due to network issues or Ensembl server availability.")
            # import traceback
            # typer.echo(f"Debug info: {traceback.format_exc()}")
            raise typer.Exit(1)
        finally:
            await transcript_crud.disconnect()
    
    # Run the async function
    asyncio.run(_load_transcripts_async())


@app.command()
def list_transcripts(
    count_only: Annotated[bool, typer.Option("--count-only", "-c", help="Show only the count of transcripts")] = False,
    limit: Annotated[int, typer.Option("--limit", "-l", help="Limit number of transcripts to display")] = 10,
):
    """List transcripts stored in the database."""
    
    async def _list_transcripts_async():
        transcript_crud = TranscriptCRUD()
        try:
            transcripts = await transcript_crud.get_all()
            
            if not transcripts:
                typer.echo("📭 No transcripts found in database.")
                typer.echo("💡 Use 'load-transcripts' command to fetch transcripts from Ensembl.")
                return
            
            total_count = len(transcripts)
            
            if count_only:
                typer.echo(f"📊 Total transcripts in database: {total_count}")
            else:
                typer.echo(f"📋 Found {total_count} transcripts in database:")
                typer.echo("=" * 50)
                
                for i, transcript in enumerate(transcripts[:limit]):
                    typer.echo(f"{i+1:3d}. {transcript.transcript_name} (ID: {transcript.id})")
                
                if total_count > limit:
                    typer.echo(f"... and {total_count - limit} more transcripts")
                    typer.echo(f"💡 Use --limit to show more or --count-only to see just the total")
                
        except Exception as e:
            typer.echo(f"❌ Error listing transcripts: {e}")
            raise typer.Exit(1)
        finally:
            await transcript_crud.disconnect()
    
    # Run the async function
    asyncio.run(_list_transcripts_async())


@app.command()
def clean_transcripts(
    pattern: Annotated[str, typer.Option("--pattern", "-p", help="Delete transcripts matching this pattern (leave empty to delete all)")] = None,
    force: Annotated[bool, typer.Option("--force", "-f", help="Skip confirmation prompt")] = False,
):
    """Clean transcripts from the database. Can delete all or by pattern."""
    
    async def _clean_transcripts_async():
        transcript_crud = TranscriptCRUD()
        try:
            # Get current count
            current_count = await transcript_crud.get_count()
            
            if current_count == 0:
                typer.echo("📭 No transcripts found in database.")
                return
            
            # Determine what will be deleted
            if pattern:
                typer.echo(f"🔍 Searching for transcripts matching pattern: '{pattern}'")
                # Preview what would be deleted
                matching = await transcript_crud.client.transcript.find_many(
                    where={"transcript_name": {"contains": pattern}}
                )
                delete_count = len(matching)
                
                if delete_count == 0:
                    typer.echo(f"📭 No transcripts found matching pattern: '{pattern}'")
                    return
                    
                typer.echo(f"⚠️  Found {delete_count} transcripts matching pattern '{pattern}'")
                action_msg = f"delete {delete_count} matching transcripts"
            else:
                delete_count = current_count
                typer.echo(f"⚠️  This will delete ALL {current_count} transcripts from the database!")
                action_msg = f"delete ALL {current_count} transcripts"
            
            # Confirmation
            if not force:
                if not typer.confirm(f"Are you sure you want to {action_msg}?"):
                    typer.echo("✅ Operation cancelled.")
                    return
            
            # Perform deletion
            typer.echo(f"🗑️  Deleting transcripts...")
            
            if pattern:
                deleted_count = await transcript_crud.delete_by_pattern(pattern)
            else:
                deleted_count = await transcript_crud.delete_all()
            
            typer.echo(f"✅ Successfully deleted {deleted_count} transcripts.")
            
            # Show final count
            final_count = await transcript_crud.get_count()
            typer.echo(f"📊 Remaining transcripts in database: {final_count}")
            
        except Exception as e:
            typer.echo(f"❌ Error cleaning transcripts: {e}")
            raise typer.Exit(1)
        finally:
            await transcript_crud.disconnect()
    
    # Run the async function
    asyncio.run(_clean_transcripts_async())


if __name__ == "__main__":
    app()

