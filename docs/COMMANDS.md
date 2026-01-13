# Commands Reference

This document provides detailed information about the PyAnnotator commands and their options.

## ⌨️ Commands

| Command | Description |
|---------|-------------|
| `annotate <file>` | Annotate VCF file with selected databases |
| `load-database <file>` | Load and register annotation database |
| `load-transcripts` | Fetch transcripts from Ensembl and store in database |
| `list-transcripts` | List transcripts stored in database |
| `clean-transcripts` | Clean/delete transcripts from database |
| `list-databases` | Show registered databases |
| `select-database` | Interactive single database selection |
| `select-databases` | Interactive multiple database selection |
| `delete-all-databases` | Remove all databases |

## Command Details

### `annotate`

```bash
python pyannotator.py annotate [OPTIONS] INPUT_FILE
```

#### **Arguments:**
- `INPUT_FILE`: Path to the VCF file to annotate (required)

#### **Options:**
- `-a, --assembly [GRCh37.75|GRCh38.105]`: Genome assembly (required)
- `-d, --databases TEXT`: Database names to use (multiple allowed)
- `-i, --interactive`: Interactive database selection mode

**Examples:**
```bash
# Use all available databases for assembly
python pyannotator.py annotate -v variant_file

# Interactive database selection
python pyannotator.py annotate -v variant_file --interactive

# Use specific databases
python pyannotator.py annotate -v variant_file --databases "RefSeq" "ClinVar"
```

### `select-databases`

```bash
python pyannotator.py select-databases [OPTIONS]
```

#### **Options:**
- `-a, --assembly [GRCh37.75|GRCh38.105]`: Filter databases by assembly

**Examples:**
```bash
# Select from all databases
python pyannotator.py select-databases

# Select only GRCh38 databases
python pyannotator.py select-databases --assembly GRCh38.105
```

### `load-database`

```bash
python pyannotator.py load-database [OPTIONS] DATABASE
```

#### **Arguments:**
- `DATABASE`: Path to the file to load (required)
- `-n, --name TEXT`: Database name
- `-a, --assembly [GRCh37.75|GRCh38.105]`: Genome assembly
- `-s, --separator TEXT`: File separator (CSV/TSV)
- `-t, --join-type [exact]`: Join operation type
- `-c, --join-column TEXT`: Join column name

**Examples:**
```bash
# Interactive mode (prompts for missing options)
python pyannotator.py load-database annotations.csv

# With all options specified
python pyannotator.py load-database annotations.csv \
  --name "RefSeq Annotations" \
  --assembly GRCh38.105 \
  --separator "," \
  --join-column "chromosome" \
  --join-type exact
```

### `load-transcripts`

```bash
python pyannotator.py load-transcripts [OPTIONS]
```

#### **Options:**
- `-f, --force`: Force reload even if transcripts already exist

**Description:**
Fetches transcript names from Ensembl databases (both GRCh37 and GRCh38) and stores them in the local SQLite database. This command connects to Ensembl's BioMart service to retrieve all human transcript IDs.

**Examples:**
```bash
# Load transcripts for the first time
python pyannotator.py load-transcripts

# Force reload transcripts (even if they already exist)
python pyannotator.py load-transcripts --force
```

#### **Performance Configuration:**
For large datasets, you can optimize performance by configuring chunk sizes in your `.env` file:

```bash
# Adjust chunk size (default: 1000)
TRANSCRIPT_BULK_CHUNK_SIZE=2000

# Adjust threshold for chunked processing (default: 1000)  
TRANSCRIPT_BULK_THRESHOLD=500
```

**Tips:**
- **Larger chunks**: Faster for bulk operations but use more memory
- **Smaller chunks**: Better for systems with limited memory or testing
- **Threshold**: Lower values use chunking for smaller datasets (useful for testing)

### `list-transcripts`

```bash
python pyannotator.py list-transcripts [OPTIONS]
```

#### **Options:**
- `-c, --count-only`: Show only the count of transcripts
- `-l, --limit INTEGER`: Limit number of transcripts to display (default: 10)

**Description:**
Lists transcripts stored in the local database. Useful for verifying that transcripts have been loaded and checking the current state of the transcript database.

**Examples:**
```bash
# Show first 10 transcripts
python pyannotator.py list-transcripts

# Show only the count
python pyannotator.py list-transcripts --count-only

# Show first 50 transcripts
python pyannotator.py list-transcripts --limit 50
```

### `clean-transcripts`

```bash
python pyannotator.py clean-transcripts [OPTIONS]
```

#### **Options:**
- `-p, --pattern TEXT`: Delete only transcripts matching this pattern
- `-f, --force`: Skip confirmation prompt

**Description:**
Cleans the transcript database by deleting transcripts. Can delete all transcripts or only those matching a specific pattern. Always shows a confirmation prompt unless `--force` is used.

**Examples:**
```bash
# Delete all transcripts (with confirmation)
python pyannotator.py clean-transcripts

# Delete all transcripts without confirmation
python pyannotator.py clean-transcripts --force

# Delete only test transcripts
python pyannotator.py clean-transcripts --pattern "TEST"

# Delete transcripts from a specific source
python pyannotator.py clean-transcripts --pattern "ENST_BULK" --force
```

**⚠️ Warning:** This operation is irreversible. Always backup your database before cleaning if you have important transcript data.

## Getting Help

```bash
python pyannotator.py <COMMAND> --help
```
