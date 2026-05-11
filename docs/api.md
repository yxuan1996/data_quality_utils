# API Reference

## Module `data_quality_utils`

### Functions

- `read_table_level_metadata(conn_str)`
  - Reads rows from `DataQuality.TableLevelMetadata`.

- `insert_table_metadata(conn_str, metadata_hash, account_or_server, original_source, storage_type, container_or_db_name, dataset_path_or_table, n_columns, table_property_dict)`
  - Inserts table metadata into `DataQuality.TableLevelMetadata`.

- `insert_column_metadata(df, conn_str)`
  - Inserts rows from a DataFrame into `DataQuality.ColumnLevelMetadata` if they do not already exist.

- `read_column_level_metadata_by_hash(conn_str, metadata_hash)`
  - Reads column metadata rows filtered by `MetadataHash`.

- `delete_column_metadata_by_hash(conn_str, metadata_hash)`
  - Deletes column metadata rows for a given `MetadataHash`.

- `insert_status_log_batch(status_log_df, conn_str, table_name='DataQuality.StatusLog', batch_size=100)`
  - Batch inserts status log rows from a DataFrame.

- `generate_metadata_hash(account_server, container_or_db, dataset_path_or_table)`
  - Generates a unique SHA-256 hash string from dataset identifiers.

### Classes

#### `SimpleDataTypeAnalyzer`

A simplified analyzer for classifying DataFrame column types.

##### Constructor

- `SimpleDataTypeAnalyzer(categorical_threshold=0.2, sample_size=100)`

##### Methods

- `analyze_dataframe(df)`
  - Analyze every column in the DataFrame and return inferred types.

- `analyze_column(series)`
  - Analyze a single Series and classify it as `datetime`, `identity`, `numeric`, `categorical`, or `reference`.

- `get_summary(df)`
  - Return a summary of inferred column types.

- `summary_to_df(df, analysis, metadata_hash)`
  - Convert a type analysis result into a metadata DataFrame.

- `override_analyzed_type(summary_df, column_name, new_analyzed_type)`
  - Update the analyzed type and identity flag for a column.

## Notes

The docs are generated manually from the project source. For the latest implementation details, check `data_quality_utils.py`.
