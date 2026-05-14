import os
import yaml

_config = None

def get_config():
    global _config
    if _config is not None:
        return _config

    file_path = os.path.join(os.path.dirname(__file__), "config.yaml")
    with open(file_path, 'r', encoding='utf-8') as file:
        config_data = yaml.safe_load(file)
    
    client = os.getenv("CLIENT")
    client_config = config_data.get('clients', {}).get(client, None)
    if client_config:
        _config = client_config
        return _config
    else:
        raise ValueError(f"Cliente '{client}' no encontrado en el archivo de configuración.")
