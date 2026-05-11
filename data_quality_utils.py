import pyodbc
import json
import pandas as pd
import re
from scipy.stats import skew, iqr
import numpy as np

import hashlib

def read_table_level_metadata(conn_str):
    """
    Reads records from TableLevelMetadata table
    """

    query = """
    SELECT * FROM DataQuality.TableLevelMetadata
    """

    try:
        with pyodbc.connect(conn_str) as conn:
            df = pd.read_sql(query, conn)
            print(f"✅ Retrieved {len(df)} rows")
            return df

    except Exception as e:
        print(f"❌ Error reading from DB for TableLevelMetadata: {e}")
        return pd.DataFrame()

def insert_table_metadata(
    conn_str,
    metadata_hash,
    account_or_server,
    original_source,
    storage_type,
    container_or_db_name,
    dataset_path_or_table,
    n_columns,
    table_property_dict
):
    """
    Inserts metadata into the TableLevelMetadata table in MS SQL Server.

    Args:
        conn_str (str): ODBC connection string.
        metadata_hash (str): Unique hash of (Account, Container, Path).
        account_or_server (str): Account or server name.
        original_source (str): SAP, SAPBI
        storage_type (str): One of 'SQL', 'Datalake', or 'Fabric'.
        container_or_db_name (str): Database or container name.
        dataset_path_or_table (str): Dataset path or table name.
        n_columns (int): Number of columns in the dataset.
        table_property_dict (dict): Additional properties to store as JSON.
    """
    # Convert dict to JSON string
    table_property_json = json.dumps(table_property_dict)

    # Validate source_type
    if storage_type not in ('SQL', 'Datalake', 'Fabric'):
        raise ValueError("Invalid StorageType. Must be 'SQL', 'Datalake', or 'Fabric'.")

    try:
        with pyodbc.connect(conn_str) as conn:
            with conn.cursor() as cursor:
                # Step 1: Check for existence
                cursor.execute("""
                    SELECT 1 FROM DataQuality.TableLevelMetadata WHERE MetadataHash = ?
                """, (metadata_hash,))
                
                if cursor.fetchone():
                    print(f"⚠️ Skipped: Metadata for '{dataset_path_or_table}' already exists.")
                else:
                    # Step 2: Perform INSERT
                    insert_query = """
                    INSERT INTO DataQuality.TableLevelMetadata (
                        MetadataHash,
                        AccountOrServer,
                        OriginalSource,
                        StorageType,
                        ContainerOrDatabaseName,
                        DatasetPathOrTable,
                        N_Columns,
                        TablePropertyJSON
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """
                    values = (
                        metadata_hash,
                        account_or_server,
                        original_source,
                        storage_type,
                        container_or_db_name,
                        dataset_path_or_table,
                        n_columns,
                        table_property_json
                    )
                    cursor.execute(insert_query, values)
                    conn.commit()
                    print(f"✅ Inserted metadata for: {dataset_path_or_table}")
    except Exception as e:
        print(f"❌ Error inserting metadata: {e}")


def insert_column_metadata(df: pd.DataFrame, conn_str: str):
    """
    Inserts each row of the DataFrame into the ColumnLevelMetadata table only if the row doesn't already exist.
    Skips existing rows and prints a message.
    """

    select_query = """
    SELECT 1 FROM DataQuality.ColumnLevelMetadata
    WHERE MetadataHash = ? AND ColumnName = ?
    """

    insert_query = """
    INSERT INTO DataQuality.ColumnLevelMetadata (
        MetadataHash,
        ColumnName,
        ColumnType,
        AnalyzedType,
        IdentityFlag,
        N_Rows,
        N_Unique,
        N_Nulls,
        ColumnSample,
        ColumnPropertyJSON
    )
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    try:
        with pyodbc.connect(conn_str) as conn:
            with conn.cursor() as cursor:
                inserted_count = 0
                for _, row in df.iterrows():
                    metadata_hash = row['MetadataHash']
                    column_name = row['ColumnName']
                    # print(column_name)

                    # Check if row already exists
                    cursor.execute(select_query, (metadata_hash, column_name))
                    if cursor.fetchone():
                        print(f"⚠️ Skipped: Column '{column_name}' already exists for MetadataHash '{metadata_hash}'.")
                        continue

                    # Prepare values for insert
                    sample_value = row.get('ColumnSample')
                    if isinstance(sample_value, (list, tuple, np.ndarray)):
                        column_sample = json.dumps(sample_value)  # serialize to JSON
                    elif sample_value is not None and not pd.isna(sample_value):
                        column_sample = str(sample_value)
                    else:
                        column_sample = None

                    values = (
                        metadata_hash,
                        column_name,
                        row['ColumnType'],
                        row['AnalyzedType'],
                        row['IdentityFlag'],
                        int(row['N_Rows']),
                        int(row['N_Unique']),
                        int(row['N_Nulls']),
                        column_sample,
                        json.dumps(row['ColumnPropertyJSON']) if isinstance(row['ColumnPropertyJSON'], (dict, list)) else row['ColumnPropertyJSON']
                    )

                    # Insert the new row
                    cursor.execute(insert_query, values)
                    inserted_count += 1

                conn.commit()
                print(f"✅ Inserted {inserted_count} new rows into ColumnLevelMetadata.")
    except Exception as e:
        print(f"❌ Error inserting column metadata: {e}")


def read_column_level_metadata_by_hash(conn_str, metadata_hash):
    """
    Reads records from ColumnLevelMetadata table for a specific MetadataHash.

    Args:
        conn_str (str): The ODBC connection string for SQL Server.
        metadata_hash (str): The MetadataHash value to filter the results.

    Returns:
        pd.DataFrame: Filtered DataFrame.
    """
    query = """
    SELECT * FROM DataQuality.ColumnLevelMetadata
    WHERE MetadataHash = ?
    """

    try:
        with pyodbc.connect(conn_str) as conn:
            df = pd.read_sql(query, conn, params=[metadata_hash])
            print(f"✅ Retrieved {len(df)} rows for MetadataHash = {metadata_hash}")
            return df

    except Exception as e:
        print(f"❌ Error reading ColumnLevelMetadata: {e}")
        return pd.DataFrame()

def delete_column_metadata_by_hash(conn_str, metadata_hash):
    """
    Deletes all rows from ColumnLevelMetadata table for a specific MetadataHash.

    Args:
        conn_str (str): The ODBC connection string for SQL Server.
        metadata_hash (str): The MetadataHash to delete.
    """
    delete_query = """
    DELETE FROM DataQuality.ColumnLevelMetadata
    WHERE MetadataHash = ?
    """

    try:
        with pyodbc.connect(conn_str) as conn:
            with conn.cursor() as cursor:
                cursor.execute(delete_query, (metadata_hash,))
                affected = cursor.rowcount
                conn.commit()
                print(f"🗑️ Deleted {affected} rows with MetadataHash = {metadata_hash}")
    except Exception as e:
        print(f"❌ Error deleting rows from ColumnLevelMetadata: {e}")


def insert_status_log_batch(status_log_df, conn_str, table_name="DataQuality.StatusLog", batch_size=100):
    """
    Batch insert rows from a dataframe into the StatusLog table using pyodbc.

    Parameters:
    - status_log_df: pd.DataFrame with the required schema
    - conn_str: SQL Server connection string
    - table_name: name of the table to insert into (default: "StatusLog")
    - batch_size: number of rows to insert per batch (default: 100)
    """
    if status_log_df.empty:
        print("No data to insert.")
        return

    insert_query = f"""
    INSERT INTO {table_name} (
        AccountServer,
        OriginalSource,
        StorageType,
        ContainerOrDatabaseName,
        DatasetPathOrTable,
        MetadataHash,
        SeverityLevel,
        ColumnName,
        IssueDescription,
        IssueDetails,
        IssuePropertyJSON
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    # Prepare rows as a list of tuples
    data_to_insert = [
        (
            row['AccountServer'],
            row['OriginalSource'],
            row['StorageType'],
            row['ContainerOrDatabaseName'],
            row['DatasetPathOrTable'],
            row['MetadataHash'],
            row['SeverityLevel'],
            row.get('ColumnName', None),
            row['IssueDescription'],
            row['IssueDetails'],
            row['IssuePropertyJSON']
        )
        for _, row in status_log_df.iterrows()
    ]

    try:
        with pyodbc.connect(conn_str) as conn:
            with conn.cursor() as cursor:
                for i in range(0, len(data_to_insert), batch_size):
                    batch = data_to_insert[i:i + batch_size]
                    cursor.executemany(insert_query, batch)
                    conn.commit()
                print(f"Inserted {len(data_to_insert)} records into {table_name}.")
    except pyodbc.Error as e:
        print("An error occurred while inserting status log:")
        print(str(e))




class SimpleDataTypeAnalyzer:
    """
    Simplified data type analyzer for 4 categories:
    Datetime, Identity, Categorical, Numeric
    """
    
    def __init__(self, categorical_threshold=0.2, sample_size=100):
        self.categorical_threshold = categorical_threshold
        self.sample_size = sample_size
    
    def analyze_dataframe(self, df):
        """Analyze all columns and return suggested types"""
        results = {}
        for column in df.columns:
            results[column] = self.analyze_column(df[column])
        return results
    
    def analyze_column(self, series):
        """Determine the best data type for a single column"""
        # Basic stats
        total_count = len(series)
        null_count = series.isnull().sum()
        non_null_count = total_count - null_count
        
        # Too early to determine. Might be identity column
        # if non_null_count == 0:
        #     return 'categorical'
        
        unique_count = series.nunique()
        unique_ratio = unique_count / non_null_count
        
        # Get sample for testing
        sample = series.dropna().head(self.sample_size)
        
        # Test in priority order
        # Numeric must come first before Categorical
        if self._is_datetime(sample):
            return 'datetime'
        elif self._is_identity(unique_ratio, non_null_count):
            return 'identity'
        elif self._is_numeric(sample):
            return 'numeric'
        elif self._is_categorical(unique_ratio):
            return 'categorical'
        elif self._is_reference(unique_ratio):
            return 'reference'
        else:
            return 'reference'  # Default to reference for unknown types
    
    def _is_datetime(self, sample):
        """Test if column contains datetime data - stricter validation"""
        if len(sample) == 0:
            return False
        
        # First check if values look like dates using patterns
        sample_str = sample.astype(str)
        
        # Common datetime patterns
        datetime_patterns = [
            r'^\d{2}\.\d{2}\.\d{4}$',  # DD.MM.YYYY
            r'^\d{4}-\d{2}-\d{2}$',    # YYYY-MM-DD
            r'^\d{2}\/\d{2}\/\d{4}$',  # DD/MM/YYYY or MM/DD/YYYY
            r'^\d{2}-\d{2}-\d{4}$',    # DD-MM-YYYY
            r'^\d{4}\/\d{2}\/\d{2}$',  # YYYY/MM/DD
        ]
        
        # Count pattern matches
        pattern_matches = 0
        for pattern in datetime_patterns:
            matches = sample_str.str.match(pattern).sum()
            pattern_matches = max(pattern_matches, matches)
        
        pattern_ratio = pattern_matches / len(sample)
        
        # Only proceed with conversion if most values match date patterns
        if pattern_ratio < 0.9:
            return False
        
        # Test pandas conversion with specific formats only
        formats_to_test = [
            '%d.%m.%Y',  # DD.MM.YYYY
            '%Y-%m-%d',  # YYYY-MM-DD
            '%d/%m/%Y',  # DD/MM/YYYY
            '%m/%d/%Y',  # MM/DD/YYYY
            '%d-%m-%Y',  # DD-MM-YYYY
            '%Y/%m/%d',  # YYYY/MM/DD
        ]
        
        for fmt in formats_to_test:
            try:
                converted = pd.to_datetime(sample, format=fmt, errors='coerce')
                success_rate = converted.notna().sum() / len(sample)
                if success_rate > 0.9:  # Higher threshold
                    return True
            except:
                continue
        
        return False
    
    def _is_identity(self, unique_ratio, non_null_count):
        """Test if column is an identity column (all unique values)"""
        # Identity columns have all unique values (or very close to it)
        # Threshold for identity column should be 1 (all unique) instead of 0.95
        return unique_ratio >= 1 and non_null_count > 10
    
    def _is_categorical(self, unique_ratio):
        """Test if column should be categorical"""
        return unique_ratio < self.categorical_threshold

    def _is_reference(self, unique_ratio):
        """
        Test if column is reference. 
        Reference columns are usually identity columns that are merged from other datasets
        Large number of unique values, but duplicates still exist, so they are not identity. 
        """
        return unique_ratio >= self.categorical_threshold
    
    def _is_numeric(self, sample):
        """Test if column contains numeric data - stricter validation"""
        if len(sample) == 0:
            return False
        
        # Convert to string and check patterns first
        sample_str = sample.astype(str)
        
        # Numeric patterns (integers, floats, with optional signs)
        numeric_patterns = [
            r'^-?\d+$',           # Integer
            r'^-?\d+\.\d+$',      # Float
            r'^-?\d+\.?\d*e[+-]?\d+$',  # Scientific notation
        ]
        
        # Count numeric-looking values
        numeric_matches = 0
        for pattern in numeric_patterns:
            matches = sample_str.str.match(pattern, case=False).sum()
            numeric_matches += matches
        
        # If most values don't look numeric, return False
        if numeric_matches / len(sample) < 0.8:
            return False
        
        # Test actual conversion
        try:
            converted = pd.to_numeric(sample, errors='coerce')
            success_rate = converted.notna().sum() / len(sample)
            return success_rate > 0.9  # Higher threshold
        except:
            return False
    
    def get_summary(self, df):
        """Get a simple summary of suggested types"""
        analysis = self.analyze_dataframe(df)
        
        summary = {
            'datetime': [],
            'identity': [],
            'reference': [],
            'categorical': [],
            'numeric': []
        }
        
        for col, dtype in analysis.items():
            if dtype in summary:
                summary[dtype].append(col)
        
        return summary

    def summary_to_df(self, df, analysis, metadata_hash):
        """Convert Summary to df"""
        
        records = []

        for analyzed_type, columns in analysis.items():
            for col in columns:
                col_data = df[col] if col in df.columns else pd.Series(dtype='object')
                sampling = list(col_data.sample(3))
                record = {
                    'MetadataHash': metadata_hash,
                    'ColumnName': col,
                    'ColumnType': str(col_data.dtype) if not col_data.empty else None,
                    'AnalyzedType': analyzed_type,
                    'IdentityFlag': 'Y' if analyzed_type == 'identity' else 'N',
                    'N_Rows': len(col_data),
                    'N_Unique': col_data.nunique(dropna=True),
                    'N_Nulls': col_data.isna().sum(),
                    'ColumnSample': sampling,
                    'ColumnPropertyJSON': json.dumps({}), # empty for now
                    
                }
                records.append(record)

        return pd.DataFrame(records)

    def override_analyzed_type(self, summary_df, column_name, new_analyzed_type):
        """
        Update the AnalyzedType and IdentityFlag for a given column in the metadata DataFrame.

        Args:
            flattened_df (pd.DataFrame): The metadata DataFrame.
            column_name (str): The column to update.
            new_analyzed_type (str): The new classification (e.g., 'categorical', 'numeric').

        Returns:
            pd.DataFrame: Updated metadata DataFrame.
        """
        if column_name not in summary_df['ColumnName'].values:
            raise ValueError(f"Column '{column_name}' not found in metadata.")

        summary_df.loc[summary_df['ColumnName'] == column_name, 'AnalyzedType'] = new_analyzed_type
        summary_df.loc[summary_df['ColumnName'] == column_name, 'IdentityFlag'] = 'Y' if new_analyzed_type == 'identity' else 'N'

        return summary_df




def generate_metadata_hash(account_server, container_or_db, dataset_path_or_table):
    """
    Generate a SHA-256 hash from three dataset identifiers.
    
    Args:
        account_server (str): The account or server name.
        container_or_db (str): The container name or database name.
        dataset_path_or_table (str): The dataset path or database table name.

    Returns:
        str: A SHA-256 hexadecimal hash string.
    """
    key_string = f"{account_server.strip().lower()}|{container_or_db.strip().lower()}|{dataset_path_or_table.strip().lower()}"
    return hashlib.sha256(key_string.encode('utf-8')).hexdigest()


def clean_numeric_series(series):
    """
    Cleans a pandas Series by converting '80-' to -80 and casting other values to float.
    Non-convertible values are replaced with NaN.

    Args:
        series (pd.Series): The input Series.

    Returns:
        pd.Series: Cleaned numeric series.
    """
    def convert(val):
        if pd.isna(val):
            return np.nan
        val_str = str(val).strip()
        # Convert '80-' → -80
        if re.match(r'^\d+-$', val_str):
            return -float(val_str[:-1])
        try:
            return float(val_str)
        except ValueError:
            return np.nan

    return series.apply(convert)


def clean_categorical_value(val):
    try:
        # Convert to float to handle values like 8790.0
        fval = float(val)
        if fval.is_integer():
            return str(int(fval))  # remove .0
        else:
            return str(fval)
    except (ValueError, TypeError):
        return str(val)


def enrich_column_property_json(df_original: pd.DataFrame, df_metadata: pd.DataFrame) -> pd.DataFrame:
    """
    Enrich the ColumnPropertyJSON field in df_metadata based on AnalyzedType and values in df_original.

    Args:
        df_original (pd.DataFrame): The original dataset.
        df_metadata (pd.DataFrame): The metadata DataFrame containing AnalyzedType info.

    Returns:
        pd.DataFrame: Updated df_metadata with ColumnPropertyJSON populated.
    """

    enriched_metadata = df_metadata.copy()

    for idx, row in enriched_metadata.iterrows():
        col_name = row['ColumnName']
        analyzed_type = row['AnalyzedType']
        
        if col_name not in df_original.columns:
            print(f"⚠️ Column '{col_name}' not found in original dataset. Skipping.")
            continue

        series = df_original[col_name].dropna()

        # Ensure we convert JSON field to dict for safe update
        json_obj = {}

        if analyzed_type == 'categorical':
            unique_vals_raw = series.dropna().unique().tolist()
            unique_vals = [clean_categorical_value(v) for v in unique_vals_raw]
            json_obj['unique_values'] = unique_vals

        elif analyzed_type == 'numeric':
            cleaned_series = clean_numeric_series(series)

            # Drop NaNs after cleaning
            cleaned_series = cleaned_series.dropna()

            if cleaned_series.empty:
                print(f"⚠️ No valid numeric values in '{col_name}' after cleaning.")
                continue

            if not pd.api.types.is_numeric_dtype(cleaned_series):
                try:
                    series = pd.to_numeric(cleaned_series)
                except Exception as e:
                    print(f"❌ Error converting {col_name} to numeric: {e}")
                    continue
            q1 = cleaned_series.quantile(0.25)
            q3 = cleaned_series.quantile(0.75)
            iqr = q3 - q1
            json_obj.update({
                'mean': cleaned_series.mean(),
                'median': cleaned_series.median(),
                'min': cleaned_series.min(),
                'max': cleaned_series.max(),
                'Q1': q1,
                'Q3': q3,
                'IQR': iqr,
                'skewness': skew(cleaned_series)
            })

        elif analyzed_type == 'datetime':
            try:
                series = pd.to_datetime(series, errors='coerce')
                earliest = series.min()
                latest = series.max()
                interval_days = (latest - earliest).days
                json_obj.update({
                    'earliest': earliest.isoformat(),
                    'latest': latest.isoformat(),
                    'interval_days': interval_days
                })
            except Exception as e:
                print(f"❌ Error parsing datetime column '{col_name}': {e}")
                continue

        # Store as JSON string in the dataframe
        enriched_metadata.at[idx, 'ColumnPropertyJSON'] = json.dumps(json_obj)

    return enriched_metadata


def run_data_quality_checks(dataset_df:pd.DataFrame, column_metadata_df:pd.DataFrame, table_metadata:dict) -> pd.DataFrame:
    """
    Runs data quality checks on the dataset using column-level metadata.
    
    Parameters:
    - dataset_df: pd.DataFrame, the new dataset to validate.
    - column_metadata_df: pd.DataFrame, metadata including column profile info.
    - table_metadata: dict, contains 'AccountServer', 'SourceType', 'ContainerOrDatabaseName',
                      'DatasetPathOrTable', and 'MetadataHash'.
    
    Returns:
    - status_log_df: pd.DataFrame, logs of issues found.
    """

    log_entries = []

    # Extract expected metadata
    expected_columns = column_metadata_df['ColumnName'].tolist()
    actual_columns = dataset_df.columns.tolist()

    def log_issue(severity, column_name, description, details="", properties={}):
        log_entries.append({
            "AccountServer": table_metadata["AccountOrServer"],
            "OriginalSource": table_metadata["OriginalSource"],
            "StorageType": table_metadata["StorageType"],
            "ContainerOrDatabaseName": table_metadata["ContainerOrDatabaseName"],
            "DatasetPathOrTable": table_metadata["DatasetPathOrTable"],
            "MetadataHash": table_metadata["MetadataHash"],
            "SeverityLevel": severity,
            "ColumnName": column_name,
            "IssueDescription": description,
            "IssueDetails": details,
            "IssuePropertyJSON": json.dumps(properties),
        })

    # 1. Check column count
    if len(expected_columns) != len(actual_columns):
        log_issue("Critical", None, "Mismatch in number of columns",
                  f"Expected {len(expected_columns)}, found {len(actual_columns)}")

    # 2. Check column names
    if set(expected_columns) != set(actual_columns):
        missing = list(set(expected_columns) - set(actual_columns))
        extra = list(set(actual_columns) - set(expected_columns))
        log_issue("Critical", None, "Mismatch in column names",
                  f"Missing: {missing}, Extra: {extra}")

    # 3. Column-level checks
    for _, row in column_metadata_df.iterrows():
        col = row['ColumnName']
        analyzed_type = row['AnalyzedType']
        column_json = json.loads(row['ColumnPropertyJSON'] or "{}")

        if col not in dataset_df.columns:
            continue

        series = dataset_df[col]

        # Categorical check
        if analyzed_type == 'categorical':
            unique_vals_raw = series.dropna().unique().tolist()
            unique_vals = [clean_categorical_value(v) for v in unique_vals_raw]
            observed = set(unique_vals)
            expected = set(column_json.get("unique_values", []))

            new_values = observed - expected
            missing_values = expected - observed

            if new_values:
                log_issue("Warning", col, "New categories detected", str(new_values),
                          {"new_categories": list(new_values)})

            if missing_values:
                log_issue("Warning", col, "Missing expected categories", str(missing_values),
                          {"missing_categories": list(missing_values)})

        # Numeric check
        elif analyzed_type == 'numeric':
            def parse_numeric(val):
                if pd.isna(val): return np.nan
                val = str(val).strip()
                if val.endswith("-") and val[:-1].isdigit():
                    return -float(val[:-1])
                try: return float(val)
                except: return np.nan

            cleaned = series.apply(parse_numeric).dropna()
            if cleaned.empty:
                continue

            q1 = column_json.get("Q1")
            q3 = column_json.get("Q3")

            if q1 is not None and q3 is not None:
                iqr_val = q3 - q1
                lower_bound = q1 - 1.5 * iqr_val
                upper_bound = q3 + 1.5 * iqr_val
                outliers = cleaned[(cleaned < lower_bound) | (cleaned > upper_bound)]
                if not outliers.empty:
                    log_issue("Warning", col, "Outliers detected",
                              f"{len(outliers)} outliers found",
                              {"outlier_count": len(outliers)})

        # Datetime check
        elif analyzed_type == 'datetime':
            parsed = pd.to_datetime(series, errors='coerce')
            n_invalid = parsed.isna().sum()
            if n_invalid > 0:
                log_issue("Warning", col, "Invalid datetime values",
                          f"{n_invalid} non-convertible or NaT values",
                          {"invalid_count": int(n_invalid)})

            # Check for Daily Frequency
            if row['IdentityFlag'] == "D":
                parsed = pd.to_datetime(parsed, utc=True, errors="coerce").dt.tz_convert(None)
                latest = parsed.max()
                today = pd.Timestamp.today().normalize()
                diff_days = (today - latest).days
                if diff_days>3:
                    log_issue("Critical", col, "Daily Dataset Not Refreshed",
                          f"Latest datetime {latest.strftime('%Y-%m-%d')}",
                          {"Latest datetime": latest.strftime('%Y-%m-%d')})


    return pd.DataFrame(log_entries)


def run_estate_master_checks(current_estate_master:pd.DataFrame, reference_estate_master:pd.DataFrame) -> pd.DataFrame:
    """
    Runs data quality checks on estate master dataset
    
    Parameters:
    - current_estate_master: the latest estate master dataset
    - reference_estate_master: the previous estate master dataset

    Approach: 
    - Uses hashing to compare dataset changes. 
    - If status_log_df is not empty, save a copy of the current_estate_master to the reference folder with the current date.
    
    Returns:
    - status_log_df: pd.DataFrame, logs of issues found.
    """

    log_entries = []

    def log_issue(severity, column_name, description, details="", properties={}):
        log_entries.append({
            "AccountServer": "adlsgdigdatalakeprd",
            "OriginalSource": "SAP",
            "StorageType": "Datalake",
            "ContainerOrDatabaseName": "curated",
            "DatasetPathOrTable": "sap_bi_compiled_master_table/compiled_sapbi_master_table.csv",
            "MetadataHash": "estate_master",
            "SeverityLevel": severity,
            "ColumnName": column_name,
            "IssueDescription": description,
            "IssueDetails": details,
            "IssuePropertyJSON": json.dumps(properties),
        })


    if current_estate_master.duplicated().any():
        print('Duplicates Present')
        log_issue('Critical', None, "Duplicates present in estate_master", "Duplicates present in estate_master", {})

    current_row_hashes = pd.util.hash_pandas_object(current_estate_master)
    reference_row_hashes = pd.util.hash_pandas_object(reference_estate_master)

    current_estate_master['row_hash'] = current_row_hashes
    reference_estate_master['row_hash'] = reference_row_hashes

    current_set = set(current_row_hashes)
    reference_set = set(reference_row_hashes)

    if (current_set != reference_set):
        print('Dataset has changed')
        current_difference = list(current_set - reference_set)
        reference_difference = list(reference_set - current_set)


        if len(current_difference)>0:
            temp_df = current_estate_master[current_estate_master['row_hash'].isin(current_difference)]
            temp_df.drop(columns=['row_hash'], inplace=True)

            log_issue('Critical', None, "Additional entries added to estate master", "Additional entries added to estate master", temp_df.to_dict(orient='list'))
        
        if len(reference_difference)>0:
            temp_df = reference_estate_master[reference_estate_master['row_hash'].isin(reference_difference)]
            temp_df.drop(columns=['row_hash'], inplace=True)

            log_issue('Critical', None, "Entries removed from estate master", "Entries removed from estate master", temp_df.to_dict(orient='list'))
        

    
    return pd.DataFrame(log_entries)




