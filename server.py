import socketio
import eventlet
from flask import Flask, send_from_directory

sio = socketio.Server(cors_allowed_origins='*')
app = Flask(__name__)
waiting_user = None

banned_words = ["matar", "suicidio", "violencia", "sexo", "amenaza"]


def moderar(mensaje):
    mensaje = mensaje.lower()
    for palabra in banned_words:
        if palabra in mensaje:
            return palabra
    return None


@sio.event
def connect(sid, environ):
    print("Usuario conectado:", sid)


@sio.event
def buscar_chat(sid):
    global waiting_user

    if waiting_user is None:
        waiting_user = sid
        sio.emit("estado", "Esperando a otra persona...", to=sid)
    else:
        room = f"sala_{waiting_user}_{sid}"

        sio.enter_room(waiting_user, room)
        sio.enter_room(sid, room)

        sio.emit("estado", "¡Conectado con alguien!", room=room)

        waiting_user = None


@sio.event
def mensaje(sid, msg):
    problema = moderar(msg)

    rooms = sio.rooms(sid)
    if len(rooms) <= 1:
        return

    room = list(rooms)[1]  # la primera room siempre es el SID

    if problema:
        sio.emit("sistema", f"⚠ Mensaje bloqueado por contener: '{problema}'", room=room)
        return

    sio.emit("mensaje", {"from": sid, "text": msg}, room=room)


@sio.event
def disconnect(sid):
    global waiting_user

    print("Usuario desconectado:", sid)
    if waiting_user == sid:
        waiting_user = None

    rooms = sio.rooms(sid)
    if len(rooms) > 1:
        room = list(rooms)[1]
        sio.emit("sistema", "La otra persona ha salido.", room=room)


@app.route("/")
def index():
    return send_from_directory("public", "index.html")


# Servidor combinado Flask + Socket.IO
if __name__ == "__main__":
    app = socketio.WSGIApp(sio, app)
    eventlet.wsgi.server(eventlet.listen(("0.0.0.0", 3000)), app)
