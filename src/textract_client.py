import boto3
from config.settings import AWS_REGION


class TextractClient:
    def __init__(self):
        self.client = boto3.client("textract", region_name=AWS_REGION)

    def analyze_document_forms(self, file_path):
        with open(file_path, "rb") as f:
            img = f.read()

        return self.client.analyze_document(
            Document={"Bytes": img},
            FeatureTypes=["FORMS", "TABLES"],
        )