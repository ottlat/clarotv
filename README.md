# Claro Video EPG

EPG XMLTV de Claro Video para cuatro regiones:

- Colombia
- Argentina
- México
- Ecuador

Perú y Chile están excluidos.

## Archivos

Los XML y sus versiones comprimidas se generan en `public/`:

| Guía | XML |
|---|---|
| Consolidada (4 países) | https://raw.githubusercontent.com/ottlat/clarotv/main/public/epg.xml |
| Colombia | https://raw.githubusercontent.com/ottlat/clarotv/main/public/colombia.xml |
| Argentina | https://raw.githubusercontent.com/ottlat/clarotv/main/public/argentina.xml |
| México | https://raw.githubusercontent.com/ottlat/clarotv/main/public/mexico.xml |
| Ecuador | https://raw.githubusercontent.com/ottlat/clarotv/main/public/ecuador.xml |

Cada archivo tiene también una versión `.xml.gz`.

## Identificadores y formato XML

Los identificadores XMLTV incluyen el país y el nombre legible del canal (por ejemplo, `claro.co.caracol.hd`). Cada elemento `programme` referencia ese mismo identificador en su atributo `channel`; cambiar el identificador no modifica títulos, horarios ni eventos. Si dos canales comparten nombre, se añade un sufijo para mantenerlos únicos.

Los archivos XML se generan con formato vertical e indentación para facilitar su lectura.

## Horarios

Los horarios se construyen a partir de `unix_begin` y `unix_end` entregados por Claro. Se escriben en XMLTV como UTC (`+0000`), siguiendo la convención de `ottlat/pe`: conservar el instante real y evitar una segunda conversión. La aplicación IPTV debe adaptar la hora a la zona horaria configurada en el dispositivo.

## Actualización

GitHub Actions consulta las cuatro regiones cada tres horas y también permite ejecución manual. La publicación se realiza solo cuando las cuatro respuestas contienen canales y programas válidos.
