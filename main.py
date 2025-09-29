import redis
from flask import Flask, request, jsonify, render_template
from concurrent.futures import ThreadPoolExecutor
import os
import json
from utilis.utils import lista_mensagens, iniciar_agentes

# -------------------- CONFIGURAÇÃO --------------------
app = Flask(__name__)
executor = ThreadPoolExecutor(max_workers=5)
redis_host = os.getenv("REDIS_HOST", "localhost")
r = redis.Redis(host="localhost", port=6379, decode_responses=True)
#r = redis.Redis(host=redis_host, port=6379, decode_responses=True)

# -------------------- ROTAS --------------------
@app.route('/', methods=['GET'])

@app.route("/index.html")
def index():
    return render_template('index.html')

@app.route('/webhook', methods=['POST'])
def webhook_receiver():
    try:
        data = request.get_json(force=True)
        print("[Webhook] Recebido:", json.dumps(data, indent=2, ensure_ascii=False))
    except Exception as e:
        print(f"⚠️ Erro ao ler JSON do webhook: {e}")
        return jsonify({"status": "erro", "mensagem": "JSON inválido"}), 400


    return jsonify({"status": "sucesso"}), 200

# -------------------- WEBHOOK REFACTORADO --------------------
@app.route('/webhook/messages/text', methods=['POST'])
def webhook_messages_text():
    try:
        data = request.get_json(force=True)
        msg = data.get("message", {})
        msg_id = msg.get("messageid")
        chat_id = msg.get("chatid")
        print(data)
        if not msg_id or not chat_id:
            return "", 200

        # Adiciona à fila Redis
        #r.rpush("mensagens_fila", json.dumps(data))
        #print(f"[Fila] Mensagem enfileirada: {msg_id}")

    except Exception as e:
        print(f"⚠️ Erro ao enfileirar mensagem: {e}")
        return jsonify({"status": "erro"}), 400

    return jsonify({"status": "enfileirada"}), 200

@app.route('/webhook/presence', methods=['POST'])
def webhook_presence():
    try:
        data = request.get_json(force=True)
    except Exception as e:
        print(f"⚠️ Erro ao processar presence: {e}")
        return jsonify({"status": "erro"}), 400
    return jsonify({"status": "sucesso"}), 200

@app.route('/webhook/groups', methods=['POST'])
def webhook_groups():
    try:
        data = request.get_json(force=True)
    except Exception as e:
        print(f"⚠️ Erro ao processar presence: {e}")
        return jsonify({"status": "erro"}), 400
    return jsonify({"status": "sucesso"}), 200

@app.route('/webhook/chats', methods=['POST'])
def webhook_chats():
    try:
        data = request.get_json(force=True)
    except Exception as e:
        print(f"⚠️ Erro ao processar chats: {e}")
        return jsonify({"status": "erro"}), 400
    return jsonify({"status": "sucesso"}), 200

@app.route('/webhook/messages_update', methods=['POST'])
def webhook_messages_update():
    try:
        data = request.get_json(force=True)
    except Exception as e:
        print(f"⚠️ Erro ao processar messages_update: {e}")
        return jsonify({"status": "erro"}), 400
    return jsonify({"status": "sucesso"}), 200

@app.route('/webhook/history', methods=['POST'])
def webhook_history():
    data = request.get_json(force=True)
    return jsonify({"status": "ok", "mensagem": "Histórico processado com sucesso!"}), 200

@app.route('/webhook/connection', methods=['POST'])
def webhook_connection():
    data = request.json
    print("🔌 Evento de conexão recebido:", data)
    # Exemplo: tratar status
    status = data.get("status")
    if status == "CONNECTED":
        print("✅ Instância conectada com sucesso")
    elif status == "DISCONNECTED":
        print("⚠️ Instância desconectada")

    return jsonify({"status": "sucesso", "mensagem": "Webhook de conexão recebido"}), 200

@app.route('/webhook/contacts', methods=['POST'])
def webhook_contacts():
    try:
        data = request.get_json(force=True)
    except Exception as e:
        print(f"⚠️ Erro ao processar messages_update: {e}")
        return jsonify({"status": "erro"}), 400
    return jsonify({"status": "sucesso"}), 200

@app.route('/webhook/messages/error', methods=['POST'])
def webhook_messages_error():
    try:
        data = request.get_json(force=True)
    except Exception as e:
        print(f"⚠️ Erro ao processar messages_update: {e}")
        return jsonify({"status": "erro"}), 400
    return jsonify({"status": "sucesso"}), 200



# -------------------- RODAR APP --------------------
if __name__ == "__main__":
    import threading
    import asyncio

    # Inicializa agentes
    asyncio.run(iniciar_agentes())

    # Start worker da fila em thread separada
    threading.Thread(target=lista_mensagens, args=(r,), daemon=True).start()

    # Roda Flask
    app.run(host="0.0.0.0", port=5000, debug=True)