import os
from dotenv import load_dotenv
from litellm import completion

load_dotenv()

response = completion(
    model="gpt-5-mini",
    messages=[
        {
            "role": "user",
            "content": "Hello! Reply in one simple sentence."
        }
    ],
    api_key=os.getenv("LITELLM_API_KEY"),
    api_base=os.getenv("LITELLM_API_BASE")
)

print(response.choices[0].message.content)