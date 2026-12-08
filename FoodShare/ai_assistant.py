"""Optional OpenAI-powered FoodShare help chat; secret stored in OS credential vault."""
from __future__ import annotations

import os

SERVICE="FoodShare"
ACCOUNT="OpenAI API key"
MODEL=os.environ.get("FOODSHARE_AI_MODEL","gpt-6-luna")


def current_key() -> str:
    """Prefer an environment variable; otherwise read from the OS credential vault."""
    environment=os.environ.get("OPENAI_API_KEY","").strip()
    if environment:return environment
    try:
        import keyring
        return (keyring.get_password(SERVICE,ACCOUNT) or "").strip()
    except Exception:
        return ""


def save_key(value:str) -> None:
    """Never write API keys into the SQLite database, QSettings or the ZIP."""
    if not value.startswith("sk-") or len(value)<20 or "\n" in value:
        raise ValueError("Invalid API key format")
    import keyring
    keyring.set_password(SERVICE,ACCOUNT,value)


def delete_key() -> None:
    try:
        import keyring
        keyring.delete_password(SERVICE,ACCOUNT)
    except Exception:
        pass


def ask_foodshare(question_history:list[dict],lang:str,key:str) -> str:
    """One bounded, non-streaming API request. Caller executes it off the UI thread."""
    from openai import OpenAI

    language={"kk":"қазақ тілінде","ru":"на русском языке","en":"in English"}.get(lang,"қазақ тілінде")
    instructions=(
        "You are the friendly FoodShare help assistant. Reply " + language + ". "
        "Explain how cafés publish surplus food, how customers reserve it, and how to use "
        "the FoodShare desktop app. Avoid claiming that you accessed the SQLite database "
        "or booked food: you cannot call local application functions. "
        "The app is a local PySide6 prototype with fictional sample offers. "
        "For food safety, advise users to confirm ingredients, storage conditions and "
        "pickup times directly with the venue. Keep replies concise and clear."
    )
    items=[{"role":m["role"],"content":str(m["content"])[:2500]}
           for m in question_history[-12:] if m.get("role") in {"user","assistant"}]
    client=OpenAI(api_key=key,timeout=30.0,max_retries=1)
    response=client.responses.create(model=MODEL,instructions=instructions,input=items,
                                     max_output_tokens=500,store=False)
    return (response.output_text or "").strip() or "No response returned."
