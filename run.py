from app import create_app

app = create_app()

if __name__ == '__main__':
    # debug=True permite que el servidor se reinicie si haces cambios en el código
    # y te muestra errores detallados en el navegador.
    app.run(debug=True)