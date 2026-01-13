# Database Integration

This document describes the database integration in PyAnnotator.

## Overview

PyAnnotator uses [Prisma](https://prisma.io) with SQLite as the database provider. The database is configured in the `prisma/schema.prisma` file and stores information about annotation sources and variants files.

## Database Schema

The database schema includes two main tables:

```mermaid
erDiagram
    Source {
        string id PK "cuid, primary key"
        datetime created_at "default: now()"
        datetime updated_at "auto-updated"
        string name
        string path
        string assembly
        string join_type
        string join_column
        string close_distance "nullable"
    }
    
    VariantsFile {
        string id PK "cuid, primary key"
        datetime created_at "default: now()"
        datetime updated_at "auto-updated"
        string name
        string path
        string assembly
    }
```

### Source

The `Source` table stores information about annotation sources:

- `id`: Unique identifier (CUID)
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp
- `name`: Source name
- `path`: File path
- `assembly`: Genome assembly
- `join_type`: Type of join operation
- `join_column`: Column used for join operations

### VariantsFile

The `VariantsFile` table stores information about variants files:

- `id`: Unique identifier (CUID)
- `created_at`: Creation timestamp
- `updated_at`: Last update timestamp
- `name`: File name
- `path`: File path
- `assembly`: Genome assembly

## CRUD Utilities

PyAnnotator provides class-based CRUD (Create, Read, Update, Delete) utilities for interacting with the database. These utilities are implemented in the `annotation/utils/prisma` directory.

### Available Classes

- `PrismaClient`: Base class that implements the singleton pattern for database connections
- `SourceCRUD`: Class for CRUD operations on the Source table
- `VariantsFileCRUD`: Class for CRUD operations on the VariantsFile table

### Usage

For detailed usage examples, see the [Prisma Database Utilities](annotation/utils/prisma/README.md) documentation.

#### Basic Example

```python
import asyncio
from annotation.utils.prisma import SourceCRUD, VariantsFileCRUD


async def example():
    # Create a Source CRUD instance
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

    # Disconnect when done
    await source_crud.disconnect()


# Run the async function
asyncio.run(example())
```

## Configuration

The database connection is configured using environment variables in the `.env` file:

```
DATABASE_PATH=db.sqlite
```

This specifies the path to the SQLite database file.
