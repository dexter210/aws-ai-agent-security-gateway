import boto3
from botocore.exceptions import ClientError

# Connect to Amazon Bedrock
bedrock = boto3.client(
    "bedrock-runtime",
    region_name="us-east-1"
)

# Our selected AI model
MODEL_ID = "us.amazon.nova-2-lite-v1:0"


def chat_with_ai(message):
    """
    Send a message to our AI banking assistant.
    """

    try:
        response = bedrock.converse(
            modelId=MODEL_ID,

            messages=[
                {
                    "role": "user",
                    "content": [
                        {"text": message}
                    ]
                }
            ],

            system=[
                {
                    "text": (
                        "You are SecureBank's fictional banking "
                        "assistant. Answer questions professionally. "
                        "Never invent customer account information."
                    )
                }
            ],

            inferenceConfig={
                "maxTokens": 200,
                "temperature": 0.3
            }
        )

        answer = response["output"]["message"]["content"][0]["text"]

        return answer

    except ClientError as error:
        error_code = error.response["Error"]["Code"]
        error_message = error.response["Error"]["Message"]

        print(f"AWS Bedrock error code: {error_code}")
        print(f"AWS Bedrock error message: {error_message}")

        return "Unable to complete the AI request."


if __name__ == "__main__":

    question = "Hello! What can you help me with?"

    print("\nCUSTOMER:")
    print(question)

    print("\nSECUREBANK AI:")
    print(chat_with_ai(question))