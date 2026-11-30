import json, time
from email.utils import formatdate
now = time.time()
def feed(title, items):
    its = "".join(f"<item><title>{t}</title><link>{l}</link><description>{d}</description><pubDate>{formatdate(now-60*i)}</pubDate></item>"
                  for i,(t,l,d) in enumerate(items))
    return f'<?xml version="1.0"?><rss version="2.0"><channel><title>{title}</title>{its}</channel></rss>'
A = feed("A", [
 ("Nintendo anuncia nuevo Zelda para Switch 2 en primavera","https://sitio-a.es/zelda","Nintendo ha confirmado un nuevo juego de Zelda para Switch 2 con lanzamiento previsto en primavera de 2027."),
 ("Estudio de Madrid cierra su juego tras despidos masivos","https://sitio-a.es/cierre","El estudio ha anunciado despidos masivos."),
 ("Hollow Knight Silksong recibe un parche de rendimiento","https://sitio-a.es/silksong","Team Cherry publica un parche centrado en el rendimiento."),
])
B = feed("B", [
 ("Nuevo Zelda para Switch 2 confirmado por Nintendo para primavera","https://sitio-b.com/zelda-switch2","Nintendo confirma un nuevo Zelda en Switch 2, previsto para la primavera de 2027."),
 ("Despidos masivos en el estudio de Madrid tras cerrar su juego","https://sitio-b.com/despidos","Despidos masivos en el estudio madrileño."),
])
open("tests/a.xml","w").write(A); open("tests/b.xml","w").write(B)
json.dump({"feeds":[{"name":"Sitio A","url":"tests/a.xml","official":False},{"name":"Sitio B","url":"tests/b.xml","official":False}]}, open("tests/feeds.test.json","w"))
c = json.load(open("config.json")); c.update(db_path="tests/test.db", output_dir="tests/public"); json.dump(c, open("tests/config.test.json","w"))
