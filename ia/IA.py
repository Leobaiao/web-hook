# ==========================
# Configuração inicial
# ==========================
import os
import types
from concurrent.futures import ThreadPoolExecutor
import ollama
from dotenv import load_dotenv
from google import genai

load_dotenv()
GENI_API_KEY = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=GENI_API_KEY)
executor = ThreadPoolExecutor(max_workers=20)

def get_ia_response_gemini(user_message, historico=None, prompt_extra=""):
    if not user_message:
        return "🤔 Não entendi sua mensagem."

    historico = historico or []

    # Resumo do histórico
    if len(historico) > 3:
        resumo = " ".join([m["content"] for m in historico[:-3]])
        historico = historico[-3:]
        historico.insert(0, {"role": "system", "content": f"Resumo: {resumo[:150]}..."})

    contexto = f"\n".join([f"{m['role']}: {m['content']}" for m in historico])
    prompt = 'Você é um amigo virtual que conversa no WhatsApp.\n Responda curto, casual, com gírias e emojis.\n Máx 60 caracteres.\n Considere o contexto e evite repetir.'
    prompt = prompt + f"{prompt_extra}\n{contexto}\nuser: {user_message}"



    try:
        response = client.models.generate_content(
            model="gemini-1.5-flash",  # ou "gemini-2.5-flash"
            contents=prompt,
            config=types.GenerateContentConfig(
                thinking_config=types.ThinkingConfig(thinking_budget=0)
            ),
        )
        return response.text.strip()
    except Exception as e:
        print(f"⚠️ Erro IA Gemini: {e}")
        return "⚠️ Deu ruim aqui 😅"

def get_ia_response_ollama(user_message, historico=None, prompt_extra=""):
    if not user_message:
        return "🤔 Não entendi sua mensagem."

    historico = historico or []
    if len(historico) > 3:
        resumo = " ".join([m["content"] for m in historico[:-3]])
        historico = historico[-3:]
        historico.insert(0, {
            "role": "system",
            "content": f"Resumo: {resumo[:150]}..."
        })

    mensagens = [{
        "role": "system",
        "content": (
            "Você é um amigo virtual que conversa no WhatsApp.\n"
            "Responda curto, casual, com gírias e emojis.\n"
            "Máx 60 caracteres.\n"
            "Considere o contexto e evite repetir."
        )
    }]

    if prompt_extra:
        mensagens.append({"role": "system", "content": prompt_extra})

    # Converte histórico para o formato correto
    for msg in historico:
        mensagens.append({
            "role": "user" if msg["role"].startswith("agente1") else "assistant",
            "content": msg["content"]
        })

    # Adiciona última fala do usuário
    mensagens.append({"role": "user", "content": user_message})

    try:
        response = ollama.chat(model="TinyLlama", messages=mensagens)
        return (
            response.get("message", {}).get("content", "").strip()
            or "😅 Não consegui pensar em nada agora."
        )
    except Exception as e:
        print(f"⚠️ Erro IA: {e}")
        return "⚠️ Deu ruim aqui 😅"
