# data_quality_utils

`data_quality_utils` is a lightweight Python package for simple data quality monitoring and metadata management with Microsoft SQL Server.

This documentation covers:

- Installation and setup
- Basic usage examples
- API reference for the package functions and classes

## Quick start

Install dependencies and start using the package:

```bash
python -m pip install -r requirements.txt
```

Then import the package:

```python
from data_quality_utils import (
    read_table_level_metadata,
    insert_table_metadata,
    insert_column_metadata,
    SimpleDataTypeAnalyzer,
    generate_metadata_hash,
)
```

## Documentation overview

- [Installation](installation.md)
- [Usage](usage.md)
- [API reference](api.md)
