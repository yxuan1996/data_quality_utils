# Usage

## Importing the package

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
```

## Connecting to SQL Server

The package expects a valid ODBC connection string for SQL Server.

```python
conn_str = (
    'DRIVER={ODBC Driver 18 for SQL Server};'
    'SERVER=your_server;DATABASE=your_db;UID=your_user;PWD=your_password'
)
```

## Example: read table metadata

```python
df = read_table_level_metadata(conn_str)
print(df.head())
```

## Example: insert table metadata

```python
metadata_hash = generate_metadata_hash('my_server', 'my_db', 'my_table')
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
```

## Example: analyze dataframe types

```python
import pandas as pd

analyzer = SimpleDataTypeAnalyzer(categorical_threshold=0.2)
df = pd.DataFrame({
    'id': [1, 2, 3],
    'name': ['A', 'B', 'C'],
    'timestamp': ['2024-01-01', '2024-01-02', '2024-01-03'],
})

analysis = analyzer.analyze_dataframe(df)
summary = analyzer.get_summary(df)
print(analysis)
print(summary)
```
