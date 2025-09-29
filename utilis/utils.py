import json
import os
import random
import re
import time
from concurrent.futures import ThreadPoolExecutor
from GTI.instancia_GTI import atualizar_status_parallel
from ia.IA import get_ia_response_gemini, get_ia_response_ollama
from dbo.dbo import carregar_agentes_do_banco, DB

executor = ThreadPoolExecutor(max_workers=5)


async def iniciar_agentes():
    global agentes_gti, agentes_conectados
    agentes_gti = carregar_agentes_do_banco(DB)
    await atualizar_status_parallel(agentes_gti)
    agentes_conectados = [ag for ag in agentes_gti if ag.conectado]
    return agentes_conectados

# -------------------- HISTÓRICO --------------------
HISTORICO_DIR = os.getenv("HISTORICO_DIR", "/data/historicos")
os.makedirs(HISTORICO_DIR, exist_ok=True)


def carregar_historico(chat_id: str):
    caminho = os.path.join(HISTORICO_DIR, f"{chat_id}.json")
    if os.path.exists(caminho):
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️ Erro ao ler histórico de {chat_id}: {e}")
    return []

def salvar_historico(chat_id: str, historico: list):
    caminho = os.path.join(HISTORICO_DIR, f"{chat_id}.json")
    try:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(historico, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"⚠️ Erro ao salvar histórico de {chat_id}: {e}")

# -------------------- PROCESSAR MENSAGEM --------------------
def tratar_mensagem(data):
    chat_id = data.get("message", {}).get("chatid", "desconhecido")
    mensagem = data.get("message", {}).get("text", "")
    is_group = data.get("message", {}).get("isGroup", False)
    is_from_me = data.get("message", {}).get("fromMe", False)
    owner = data.get("message", {}).get("owner", "")
    sender = data.get("message", {}).get("sender", "")
    msg_id = data.get("message", {}).get("messageid", "")
    match = re.search(r"(\d+)@", sender)
    numero = match.group(1) if match else None

    if chat_id == "desconhecido" or not mensagem or is_from_me:
        return None

    historico = carregar_historico(chat_id)

    # Obter resposta da IA
    resposta = get_ia_response_gemini(mensagem, historico)

    agente = None

    if is_group and not is_from_me:
        chat_name = data.get("message", {}).get("groupName", chat_id)
        # envia mensagem para grupo com um agente aleatório
        candidatos = [a for a in agentes_conectados if a.numero != numero]
        if not candidatos:
            # só tem o próprio, então usa ele mesmo ou decide o que fazer
            agente = agentes_conectados[0]
        else:
            agente = random.choice(candidatos)
            agente.enviar_mensagem(chat_id, resposta, msg_id)
        print(f"✏️{chat_name} enviou: {mensagem} \n 🤖{agente.nome} respondeu no grupo {chat_name}: {resposta} 🤖")

    if not is_group and not is_from_me:
        # mensagem privada
        for ag in agentes_conectados:
            #print(data)
            if ag.numero == owner:
                ag.enviar_mensagem(numero, resposta, msg_id)
                agente = ag
                print(f"🤖 {agente.nome} respondeu para {numero}: {resposta} 🤖")

    # salvar histórico
    if agente:
        historico.append({
            "role": "assistant",
            "content": resposta,
            "group": is_group,
            "timestamp": int(time.time() * 1000),
            "data": time.strftime("%d/%m/%Y %H:%M:%S", time.localtime())
        })
        salvar_historico(chat_id, historico)
        return resposta

    return None

def responde_aleatorio(numero, resposta):
    global agentes_conectados
    if not agentes_conectados:
        return None
    ag = random.randrange(len(agentes_conectados))
    agentes_conectados[ag].enviar_mensagem(numero, resposta)
    return agentes_conectados[ag]


def processar_mensagem(chat_id, mensagem, from_me=False):
    if not mensagem:
        return

    historico = carregar_historico(chat_id)

    if not from_me:
        # Salva mensagem do usuário
        historico.append({
            "role": "user",
            "content": mensagem,
            "timestamp": int(time.time() * 1000)
        })
        salvar_historico(chat_id, historico)

        def responder():
            resposta = get_ia_response_ollama(mensagem, historico, "responda de forma educada e curta")
            if resposta:
                if not agentes_conectados:
                    iniciar_agentes()
                agente = responde_aleatorio(chat_id, resposta)
                if agente:
                    historico.append({
                        "role": "assistant",
                        "content": resposta,
                        "timestamp": int(time.time() * 1000)
                    })
                    salvar_historico(chat_id, historico)
                    print(f"[Responder] {agente.nome} enviou mensagem para {chat_id}: {resposta}")
                else:
                    print(f"⚠️ Nenhum agente disponível para enviar mensagem para {chat_id}")

        executor.submit(responder)
    else:
        print(f"Mensagem do agente ({chat_id}): {mensagem}")

# -------------------- FUNÇÕES AUXILIARES --------------------

def extrair_chat_id(data):
    return str(
        data.get("message", {}).get("chatid")
        or data.get("message", {}).get("chatName")
        or data.get("chatid")
        or data.get("chatName")
        or data.get("phone")
        or "desconhecido"
    )

def extrair_mensagem(data):
    if "message" in data and isinstance(data["message"], dict) and "text" in data["message"]:
        return str(data["message"]["text"])
    if "text" in data:
        if isinstance(data["text"], dict):
            return data["text"].get("message", "")
        return str(data["text"])
    if "mensagem" in data:
        return str(data["mensagem"])
    return ""

def lista_mensagens(r):
    print("[Worker] Iniciando processamento da fila...")
    while True:
        item = r.lpop("mensagens_fila")
        if item:
            try:
                data = json.loads(item)
                msg = data.get("message", {})
                msg_id = msg.get("messageid")
                chat_id = msg.get("chatid")

                # Lock Redis atômico
                lock_key = f"msg_lock:{chat_id}:{msg_id}"
                if not r.set(lock_key, 1, ex=3600, nx=True):
                    #print(f"[Ignorada] Mensagem já processada: {msg_id}")
                    continue

                # Processa a mensagem
                resposta = tratar_mensagem(data)
                if resposta:
                    print(f"[Worker] Mensagem processada: {msg_id}")

            except Exception as e:
                print(f"⚠️ Erro ao processar item da fila: {e}")
        else:
            time.sleep(0.05)  # evita 100% CPU quando fila vazia