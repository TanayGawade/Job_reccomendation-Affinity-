<<<<<<< HEAD
import pandas as pd
from datetime import datetime
import great_expectations as ge
import re

#  CONFIG 
CSV_PATH = 'input.csv'  # Change CSV file path
CRITICAL_FIELDS = ['fecha_nacimiento', 'job_title', 'experience_months']

# LOAD DATA
def load_data(path):
    return pd.read_csv(path)

#  FEATURE ENGINEERING 
def compute_age(fecha_nacimiento):
    try:
        birth_date = pd.to_datetime(fecha_nacimiento, errors='coerce')
        if pd.isnull(birth_date):
            return None
        today = pd.Timestamp('today')
        return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
    except Exception:
        return None

def compute_total_experience(row):
    return row.get('experience_months', None)

def infer_seniority(total_experience, job_title):
    if total_experience is None:
        return 'Unknown'
    if total_experience < 24:
        return 'Junior'
    elif total_experience < 60:
        return 'Mid'
    else:
        return 'Senior'

# DATA QUALITY CHECKS 
def run_quality_checks(df):
    gdf = ge.from_pandas(df)
    # <5% missing in critical fields
    for field in CRITICAL_FIELDS:
        gdf.expect_column_values_to_not_be_null(field, mostly=0.95)
    # No invalid dates
    gdf.expect_column_values_to_match_regex('fecha_nacimiento', r'^\\d{4}-\\d{2}-\\d{2}')
    # Consistent categorical mappings (example: gender)
    if 'gender' in df.columns:
        gdf.expect_column_values_to_be_in_set('gender', ['male', 'female', 'other'])
    results = gdf.validate()
    print('Great Expectations results:', results)
    return results

# MAIN PIPELINE 
def main():
    df = load_data(CSV_PATH)
    # Compute derived features
    df['age'] = df['fecha_nacimiento'].apply(compute_age)
    df['total_experience'] = df.apply(compute_total_experience, axis=1)
    df['seniority'] = df.apply(lambda row: infer_seniority(row['total_experience'], row.get('job_title', '')), axis=1)
    # Run data quality checks
    run_quality_checks(df)
    # Save processed data
    df.to_csv('processed_with_features.csv', index=False)
    print('Feature engineering and quality checks complete. Output: processed_with_features.csv')

if __name__ == '__main__':
=======
import pandas as pd
from datetime import datetime
import great_expectations as ge
import re

#  CONFIG 
CSV_PATH = 'input.csv'  # Change CSV file path
CRITICAL_FIELDS = ['fecha_nacimiento', 'job_title', 'experience_months']

# LOAD DATA
def load_data(path):
    return pd.read_csv(path)

#  FEATURE ENGINEERING 
def compute_age(fecha_nacimiento):
    try:
        birth_date = pd.to_datetime(fecha_nacimiento, errors='coerce')
        if pd.isnull(birth_date):
            return None
        today = pd.Timestamp('today')
        return today.year - birth_date.year - ((today.month, today.day) < (birth_date.month, birth_date.day))
    except Exception:
        return None

def compute_total_experience(row):
    return row.get('experience_months', None)

def infer_seniority(total_experience, job_title):
    if total_experience is None:
        return 'Unknown'
    if total_experience < 24:
        return 'Junior'
    elif total_experience < 60:
        return 'Mid'
    else:
        return 'Senior'

# DATA QUALITY CHECKS 
def run_quality_checks(df):
    gdf = ge.from_pandas(df)
    # <5% missing in critical fields
    for field in CRITICAL_FIELDS:
        gdf.expect_column_values_to_not_be_null(field, mostly=0.95)
    # No invalid dates
    gdf.expect_column_values_to_match_regex('fecha_nacimiento', r'^\\d{4}-\\d{2}-\\d{2}')
    # Consistent categorical mappings (example: gender)
    if 'gender' in df.columns:
        gdf.expect_column_values_to_be_in_set('gender', ['male', 'female', 'other'])
    results = gdf.validate()
    print('Great Expectations results:', results)
    return results

# MAIN PIPELINE 
def main():
    df = load_data(CSV_PATH)
    # Compute derived features
    df['age'] = df['fecha_nacimiento'].apply(compute_age)
    df['total_experience'] = df.apply(compute_total_experience, axis=1)
    df['seniority'] = df.apply(lambda row: infer_seniority(row['total_experience'], row.get('job_title', '')), axis=1)
    # Run data quality checks
    run_quality_checks(df)
    # Save processed data
    df.to_csv('processed_with_features.csv', index=False)
    print('Feature engineering and quality checks complete. Output: processed_with_features.csv')

if __name__ == '__main__':
>>>>>>> f96a982747e9daff13f06930865aa556e99118d7
    main() 