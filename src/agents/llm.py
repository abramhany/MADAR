from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
import os
from dotenv import load_dotenv
load_dotenv()
LLM_API = os.getenv("LLM_API")
AGENT_MODEL_NAME = os.getenv("AGENT_MODEL_NAME")
VIZ_MODEL_NAME = os.getenv("VIZ_MODEL_NAME")



AGENT_LLM = ChatGroq(model=AGENT_MODEL_NAME,
                     api_key=LLM_API,
                     temperature=0,
                     max_retries=5)



VIZ_LLM = ChatGroq(
    api_key=LLM_API,
    model=VIZ_MODEL_NAME,
    temperature=0,
    max_retries=5,
)