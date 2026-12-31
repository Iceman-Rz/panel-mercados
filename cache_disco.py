"""Guarda en disco lo descargado para que la app no empiece de cero al reiniciar."""
import atexit, os, pickle, threading, time

def activar(cache, fallo, carpeta):
    ruta = os.path.join(os.environ.get("DATA_DIR", carpeta), "cache.pkl")
    try:
        with open(ruta, "rb") as f:
            cache.update(pickle.load(f))
    except Exception:
        pass  # primera vez o archivo dañado: se vuelve a descargar

    def guardar():
        try:
            datos = {k: v for k, v in list(cache.items()) if v[1] is not fallo}
            with open(ruta + ".tmp", "wb") as f:
                pickle.dump(datos, f)
            os.replace(ruta + ".tmp", ruta)
        except Exception as e:
            print("No se pudo guardar la caché:", e)

    def bucle():
        while True:
            time.sleep(60)
            guardar()

    threading.Thread(target=bucle, daemon=True).start()
    atexit.register(guardar)
