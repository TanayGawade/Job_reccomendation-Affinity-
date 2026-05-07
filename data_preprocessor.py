<<<<<<< HEAD
import json
import re
import pandas as pd
from dateutil import parser as date_parser
from typing import Any, Dict, List, Optional
import os

class DataPreprocessor:
    def __init__(self, sample_json: Dict[str, Any]):
        self.sample_json = sample_json
        self.schema = self.infer_schema(sample_json)
        self.date_fields = self.detect_date_fields(sample_json)
        self.location_fields = self.detect_location_fields(sample_json)
        # Placeholders for encoders/scalers
        self.encoders = {}
        self.scalers = {}

    def infer_schema(self, sample: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """
        Infer schema: type, required/optional for each field.
        """
        schema = {}
        for k, v in sample.items():
            field_type = type(v).__name__
            required = v is not None and v != ''
            schema[k] = {'type': field_type, 'required': required}
        return schema

    def detect_date_fields(self, sample: Dict[str, Any]) -> List[str]:
        date_fields = []
        for k, v in sample.items():
            if isinstance(v, str):
                try:
                    date_parser.parse(v)
                    date_fields.append(k)
                except Exception:
                    continue
        return date_fields

    def detect_location_fields(self, sample: Dict[str, Any]) -> List[str]:
        location_fields = []
        for k, v in sample.items():
            if isinstance(v, str) and (',' in v) and (k.lower() in ['location', 'address', 'place']):
                location_fields.append(k)
        return location_fields

    def normalize_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        for field in self.date_fields:
            df[field] = pd.to_datetime(df[field], errors='coerce').dt.strftime('%Y-%m-%dT%H:%M:%SZ')
        return df

    def split_locations(self, df: pd.DataFrame) -> pd.DataFrame:
        for field in self.location_fields:
            split_cols = df[field].str.split(',', expand=True)
            if split_cols.shape[1] == 3:
                df[f'{field}_city'] = split_cols[0].str.strip()
                df[f'{field}_state'] = split_cols[1].str.strip()
                df[f'{field}_country'] = split_cols[2].str.strip()
        return df

    # Placeholders for further steps
    def handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        # TODO: Implement missing value handling
        return df

    def clean_text_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        # TODO: Implement text cleaning
        return df

    def encode_categorical(self, df: pd.DataFrame) -> pd.DataFrame:
        # TODO: Implement categorical encoding
        return df

    def scale_continuous(self, df: pd.DataFrame) -> pd.DataFrame:
        # TODO: Implement scaling and serialization
        return df

    def preprocess(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        df = pd.DataFrame(data)
        df = self.normalize_dates(df)
        df = self.split_locations(df)
        df = self.handle_missing_values(df)
        df = self.clean_text_fields(df)
        df = self.encode_categorical(df)
        df = self.scale_continuous(df)
        return df

    def save_artifacts(self, path: str = 'objects/'):
        # TODO: Save encoders and scalers
        pass

# Example usage (to be removed or adapted for actual use):
if __name__ == '__main__':
    sample = {
        "name": "John Doe",
        "dob": "1990-01-01",
        "location": "New York, NY, USA",
        "gender": "male",
        "extracto": "<p>Experienced engineer</p>",
        "age": 33,
        "experience_months": 60
    }
    dp = DataPreprocessor(sample)
=======
import json
import re
import pandas as pd
from dateutil import parser as date_parser
from typing import Any, Dict, List, Optional
import os

class DataPreprocessor:
    def __init__(self, sample_json: Dict[str, Any]):
        self.sample_json = sample_json
        self.schema = self.infer_schema(sample_json)
        self.date_fields = self.detect_date_fields(sample_json)
        self.location_fields = self.detect_location_fields(sample_json)
        # Placeholders for encoders/scalers
        self.encoders = {}
        self.scalers = {}

    def infer_schema(self, sample: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """
        Infer schema: type, required/optional for each field.
        """
        schema = {}
        for k, v in sample.items():
            field_type = type(v).__name__
            required = v is not None and v != ''
            schema[k] = {'type': field_type, 'required': required}
        return schema

    def detect_date_fields(self, sample: Dict[str, Any]) -> List[str]:
        date_fields = []
        for k, v in sample.items():
            if isinstance(v, str):
                try:
                    date_parser.parse(v)
                    date_fields.append(k)
                except Exception:
                    continue
        return date_fields

    def detect_location_fields(self, sample: Dict[str, Any]) -> List[str]:
        location_fields = []
        for k, v in sample.items():
            if isinstance(v, str) and (',' in v) and (k.lower() in ['location', 'address', 'place']):
                location_fields.append(k)
        return location_fields

    def normalize_dates(self, df: pd.DataFrame) -> pd.DataFrame:
        for field in self.date_fields:
            df[field] = pd.to_datetime(df[field], errors='coerce').dt.strftime('%Y-%m-%dT%H:%M:%SZ')
        return df

    def split_locations(self, df: pd.DataFrame) -> pd.DataFrame:
        for field in self.location_fields:
            split_cols = df[field].str.split(',', expand=True)
            if split_cols.shape[1] == 3:
                df[f'{field}_city'] = split_cols[0].str.strip()
                df[f'{field}_state'] = split_cols[1].str.strip()
                df[f'{field}_country'] = split_cols[2].str.strip()
        return df

    # Placeholders for further steps
    def handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        # TODO: Implement missing value handling
        return df

    def clean_text_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        # TODO: Implement text cleaning
        return df

    def encode_categorical(self, df: pd.DataFrame) -> pd.DataFrame:
        # TODO: Implement categorical encoding
        return df

    def scale_continuous(self, df: pd.DataFrame) -> pd.DataFrame:
        # TODO: Implement scaling and serialization
        return df

    def preprocess(self, data: List[Dict[str, Any]]) -> pd.DataFrame:
        df = pd.DataFrame(data)
        df = self.normalize_dates(df)
        df = self.split_locations(df)
        df = self.handle_missing_values(df)
        df = self.clean_text_fields(df)
        df = self.encode_categorical(df)
        df = self.scale_continuous(df)
        return df

    def save_artifacts(self, path: str = 'objects/'):
        # TODO: Save encoders and scalers
        pass

# Example usage (to be removed or adapted for actual use):
if __name__ == '__main__':
    sample = {
        "name": "John Doe",
        "dob": "1990-01-01",
        "location": "New York, NY, USA",
        "gender": "male",
        "extracto": "<p>Experienced engineer</p>",
        "age": 33,
        "experience_months": 60
    }
    dp = DataPreprocessor(sample)
>>>>>>> f96a982747e9daff13f06930865aa556e99118d7
    print("Schema:", json.dumps(dp.schema, indent=2)) 