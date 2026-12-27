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

GitHub Actions consulta las cuatro regiones cada tres horas y también permite ejecución manual. Cada país se valida de forma independiente: si la fuente entrega canales y programas válidos, su guía se actualiza (`actualizado`); si falla o devuelve datos vacíos o inválidos, se recuperan únicamente sus canales y programas de la última guía consolidada válida, identificados por el prefijo `claro.<país>.` (`conservado`). Si no existe un respaldo válido para cualquiera de los países afectados, la generación se detiene sin publicar una guía incompleta. El archivo `public/validation.json` informa el estado por país. Las pruebas de Pull Request generan un artefacto, pero no publican ni modifican `main`.
