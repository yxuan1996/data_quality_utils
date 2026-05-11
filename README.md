# data_quality_utils

`data_quality_utils` provides lightweight utility functions for simple data quality monitoring and metadata management with Microsoft SQL Server.

## Features

- Read and insert table-level metadata
- Insert column-level metadata from Pandas DataFrames
- Query and delete metadata by hash
- Batch insert status logs
- Analyze DataFrame columns to infer data types (`datetime`, `identity`, `numeric`, `categorical`, `reference`)
- Generate consistent metadata hash keys for dataset identification

## Installation

```bash
pip install https://github.com/yxuan1996/data_quality_utils/releases/download/Production/data_quality_utils-0.3.5-py3-none-any.whl
```

## Usage

```python
from data_quality_utils import (
    read_table_level_metadata,
    insert_table_metadata,
    insert_column_metadata,
    read_column_level_metadata_by_hash,
    delete_column_metadata_by_hash,
    insert_status_log_batch,
    SimpleDataTypeAnalyzer,
    generate_metadata_hash,
)

conn_str = (
    'DRIVER={ODBC Driver 18 for SQL Server};'
    'SERVER=your_server;DATABASE=your_db;UID=your_user;PWD=your_password'
)

# Read table-level metadata
metadata_df = read_table_level_metadata(conn_str)
print(metadata_df.head())

# Generate a stable metadata hash
metadata_hash = generate_metadata_hash('my_server', 'my_db', 'my_table')

# Insert table metadata
insert_table_metadata(
    conn_str=conn_str,
    metadata_hash=metadata_hash,
    account_or_server='my_server',
    original_source='SAP',
    storage_type='SQL',
    container_or_db_name='my_db',
    dataset_path_or_table='my_table',
    n_columns=10,
    table_property_dict={'source': 'etl', 'environment': 'prod'},
)

# Analyze DataFrame column types
import pandas as pd

df = pd.DataFrame({
    'id': [1, 2, 3],
    'name': ['A', 'B', 'C'],
    'timestamp': ['2024-01-01', '2024-01-02', '2024-01-03'],
})

analyzer = SimpleDataTypeAnalyzer()
print(analyzer.analyze_dataframe(df))
```

## Documentation

Full documentation is available in the `docs/` folder and can be served with MkDocs:

```bash
mkdocs serve
```

