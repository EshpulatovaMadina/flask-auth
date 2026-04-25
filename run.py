from app import create_app, db

app = create_app()


@app.shell_context_processor
def shell_context():
    from app.models import User, Note
    return {"db": db, "User": User, "Note": Note}


if __name__ == "__main__":
    app.run(debug=True)
