# Prisma Database Utilities

This directory contains class-based helpers to interact with the Prisma database.

## Structure

- `client.py`: Contains the base `PrismaClient` class that implements the singleton pattern for database connections.
- `source.py`: Contains the `SourceCRUD` class for CRUD operations on the Source table.
- `variants_file.py`: Contains the `VariantsFileCRUD` class for CRUD operations on the VariantsFile table.
- `example.py`: Contains example usage of the CRUD classes.
- `__init__.py`: Exports the classes for easy importing.

## Usage

### Importing the Classes

```python
# Import all classes
from annotation.utils.prisma import PrismaClient, SourceCRUD, VariantsFileCRUD

# Or import individual classes
from annotation.utils.prisma import PrismaClient
from annotation.utils.prisma import SourceCRUD
from annotation.utils.prisma import VariantsFileCRUD
```

### Working with Sources

```python
import asyncio
from annotation.utils.prisma import SourceCRUD


async def work_with_sources():
    # Create an instance of SourceCRUD
    source_crud = SourceCRUD()

    # Create a new source
    new_source = await source_crud.create(
        name="Example Source",
        path="/path/to/source",
        assembly="GRCh38",
        join_type="LEFT",
        join_column="id"
    )

    # Get all sources
    all_sources = await source_crud.get_all()

    # Get a source by ID
    source = await source_crud.get_by_id(new_source.id)

    # Get sources by name
    sources_by_name = await source_crud.get_by_name("Example Source")

    # Get sources by assembly
    sources_by_assembly = await source_crud.get_by_assembly("GRCh38")

    # Update a source
    updated_source = await source_crud.update(
        new_source.id,
        {"name": "Updated Source Name"}
    )

    # Delete a source
    deleted_source = await source_crud.delete(new_source.id)

    # Disconnect when done
    await source_crud.disconnect()


# Run the async function
asyncio.run(work_with_sources())
```

### Working with Variants Files

```python
import asyncio
from annotation.utils.prisma import VariantsFileCRUD


async def work_with_variants_files():
    # Create an instance of VariantsFileCRUD
    variants_file_crud = VariantsFileCRUD()

    # Create a new variants file
    new_variants_file = await variants_file_crud.create(
        name="Example Variants File",
        path="/path/to/variants",
        assembly="GRCh38"
    )

    # Get all variants files
    all_variants_files = await variants_file_crud.get_all()

    # Get a variants file by ID
    variants_file = await variants_file_crud.get_by_id(new_variants_file.id)

    # Get variants files by name
    variants_files_by_name = await variants_file_crud.get_by_name("Example Variants File")

    # Get variants files by assembly
    variants_files_by_assembly = await variants_file_crud.get_by_assembly("GRCh38")

    # Update a variants file
    updated_variants_file = await variants_file_crud.update(
        new_variants_file.id,
        {"name": "Updated Variants File Name"}
    )

    # Delete a variants file
    deleted_variants_file = await variants_file_crud.delete(new_variants_file.id)

    # Disconnect when done
    await variants_file_crud.disconnect()


# Run the async function
asyncio.run(work_with_variants_files())
```

## Notes

- The classes use the singleton pattern to ensure only one Prisma client instance is created.
- All methods are asynchronous and should be called with `await`.
- Remember to disconnect from the database when you're done using it.
- The database connection details are loaded from the `.env` file.