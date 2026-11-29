import os
from dotenv import load_dotenv

load_dotenv()

class LLMService:
    """
    Service wrapper for communicating with the official Google GenAI SDK (google-genai).
    Uses gemini-flash-lite-latest for optimal free-tier rate limit performance.
    """
    def __init__(self, api_key: str = None, model_name: str = "gemini-flash-lite-latest"):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model_name = model_name
        self.client = None
        
        if self.api_key and self.api_key.strip() and self.api_key != "your_gemini_api_key_here":
            try:
                os.environ["GEMINI_API_KEY"] = self.api_key.strip()
                from google import genai
                self.client = genai.Client(api_key=self.api_key.strip())
            except Exception as e:
                print(f"[WARNING] Could not initialize official google-genai client: {e}")

    def generate_answer(self, prompt: str, system_instruction: str = None) -> str:
        if self.client:
            from google.genai import types
            
            config = types.GenerateContentConfig(
                temperature=0.2,
                system_instruction=system_instruction
            )
            
            # Use light models optimized for Google AI Studio free tier limits
            candidate_models = [
                self.model_name,
                "gemini-flash-lite-latest",
                "gemini-2.0-flash-lite",
                "gemini-flash-latest"
            ]
            
            for model in candidate_models:
                try:
                    response = self.client.models.generate_content(
                        model=model,
                        contents=prompt,
                        config=config
                    )
                    if response and response.text:
                        return response.text.strip()
                except Exception as err:
                    continue
                    
        # Grounded context synthesizer fallback if offline or unexpected API failure
        return self._fallback_context_synthesis(prompt)

    def _fallback_context_synthesis(self, prompt: str) -> str:
        lines = prompt.split('\n')
        context_lines = []
        in_context = False
        
        for line in lines:
            if "CONTEXT FROM RESEARCH PAPER:" in line:
                in_context = True
                continue
            if "USER QUESTION:" in line:
                in_context = False
                continue
            if in_context and line.strip() and not line.startswith("="):
                context_lines.append(line.strip())
                
        if not context_lines:
            return "Based on the provided research paper, the requested information was not found."
            
        synthesis = "Based on the retrieved context from the research paper:\n\n"
        synthesis += "\n".join([f"• {line}" for line in context_lines[:3]])
        return synthesis

if __name__ == "__main__":
    service = LLMService()
    print("Testing LLM Response:")
    print(service.generate_answer("Say Hello Gemini!"))
