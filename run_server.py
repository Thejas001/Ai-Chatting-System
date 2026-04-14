import app


if __name__ == "__main__":
    app.socketio.run(
        app.app,
        host="127.0.0.1",
        port=5000,
        debug=False,
        allow_unsafe_werkzeug=True,
    )
