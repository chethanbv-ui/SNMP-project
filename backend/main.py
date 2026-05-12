import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from groq import Groq
from dotenv import load_dotenv
from snmp_utils import snmp_get

# Load Environment Variables from .env file
load_dotenv()
api_key = os.getenv("GROQ_API_KEY")

if not api_key or api_key == "your_groq_key_here":
    print("Warning: GROQ_API_KEY is not set or invalid.")

# Initialize Groq Client (will fail later if api_key is missing when used, but allows app to start)
try:
    client = Groq(api_key=api_key)
except Exception as e:
    client = None
    print(f"Failed to initialize Groq client: {e}")

app = FastAPI(title="SNMP Agent API")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

class ChatRequest(BaseModel):
    user_query: str
    target_host: str = "localhost"
    community_string: str = "public"
    model_choice: str = "llama-3.3-70b-versatile"

@app.get("/")
async def root():
    return {"status": "SNMP Backend API is running", "message": "Access the frontend on port 5173"}

@app.post("/api/chat")
async def chat_endpoint(request: ChatRequest):
    if not client:
        raise HTTPException(status_code=500, detail="Groq client not initialized. Check API Key.")

    system_prompt = f"""
    You are the 'SNMP Intelligence Agent'. Your job is to translate user requests into SNMP GetRequests.
    
    TARGET: {request.target_host}
    COMMUNITY: {request.community_string}
    
    GUIDELINES:
    1. Identify the OID based on user query.
    2. Common OID Mapping:
       - 'description' or 'sysDescr' -> 1.3.6.1.2.1.1.1.0
       - 'uptime' or 'sysUpTime' -> 1.3.6.1.2.1.1.3.0
       - 'name' or 'sysName' -> 1.3.6.1.2.1.1.5.0
       - 'location' or 'sysLocation' -> 1.3.6.1.2.1.1.6.0
    
    3. RESPONSE FORMAT: You MUST respond with a JSON object.
       Example: {{"tool": "snmp_get", "args": {{"target": "{request.target_host}", "community": "{request.community_string}", "oid": "1.3.6.1.2.1.1.1.0"}}}}
    """

    try:
        # Step 1: LLM determines the tool
        response = client.chat.completions.create(
            model=request.model_choice,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": request.user_query}
            ],
            response_format={"type": "json_object"}
        )
        
        decision = json.loads(response.choices[0].message.content)
        
        if decision.get("tool") == "snmp_get":
            args = decision["args"]
            
            # Step 2: Fetch SNMP data
            raw_result = snmp_get(args['target'], args['community'], args['oid'])
            
            # Step 3: LLM Explains the result
            analysis_messages = [
                {"role": "system", "content": "You are a network expert. Explain the following SNMP result concisely."},
                {"role": "user", "content": f"The SNMP request for {request.user_query} returned: {raw_result}. Explain this result."}
            ]
            
            final_response = client.chat.completions.create(
                model=request.model_choice,
                messages=analysis_messages
            )
            
            return {
                "response": final_response.choices[0].message.content,
                "raw_data": raw_result,
                "oid": args['oid']
            }
        else:
            return {
                "response": "I couldn't identify the specific SNMP metric. Try asking for 'uptime' or 'system description'.",
                "raw_data": None,
                "oid": None
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
