import openai
import os
import json
import logging
import yaml

logger = logging.getLogger("Major Classifier")

# gpt-4o-mini se retira el 14-01-2027; gpt-6-luna es su reemplazo oficial. Con
# reasoning_effort "none" responde sin razonamiento y acepta temperature 0 y funciones.
OPENAI_MODEL = os.getenv("OPENAI_PARSER_MODEL", "gpt-6-luna")
OPENAI_EXTRA_BODY = {"reasoning_effort": "none"}

class MajorClassifier:

    def __init__(self, majors):
        self.majors = majors
        self.majors_dict = {val["major"]:val["description"] for val in self.majors}
        logger.debug("Initialized Major Classifier")

    def cargar_carreras(self, path):
        with open(path, 'r', encoding='utf-8') as archivo:
            data = yaml.safe_load(archivo)
        return data

    def run(self, text):
        content = f"""###Majors###\n{self.majors_dict}\n\n###Instructions###\nClassify the following resume or job offer into its CORE major(s). Be strict and conservative.

        For a RESUME: return ONLY the major(s) the person actually studied (normally exactly ONE; return a second one only if the person clearly holds two degrees). Do NOT add tangential or "related" majors.

        For a JOB OFFER: return ONLY the major(s) directly required to do the job. Do NOT add loosely-related majors. A software/developer role is computer/systems engineering — do NOT also tag it with industrial, electronic, business administration, etc. A sales/commercial role is business/marketing — do NOT tag it with systems engineering.

        Prefer fewer, precise labels over many. If unsure, pick the single best-fitting major.\n\n
        {text}\n"""

        function = {
        "name": "predict_major",
        "description": "Predict the majors for given resume or job offer",
        "parameters": {
            "type": "object",
            "properties": {
                "prediction": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": list(self.majors_dict.keys())
                    },
                    "description": "The predicted majors."
                }
            },
            "required": [
                "prediction"
            ]
        }
        }

        r = openai.chat.completions.create(
        model=OPENAI_MODEL,
        extra_body=OPENAI_EXTRA_BODY,
        temperature=0.0,
        messages=[{"role": "user", "content": content}],
        functions=[function],
        function_call={"name": "predict_major"}
        )

        logger.debug("Classified majors for the given text")
        return json.loads(r.choices[0].message.function_call.arguments)["prediction"]