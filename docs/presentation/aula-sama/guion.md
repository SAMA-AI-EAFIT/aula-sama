# Guion · Avance de Aula SAMA para el equipo SAMA–DAGRAN

Este archivo alimenta las notas del presentador (tecla `S` durante la presentación).
Cada bloque `## CLAVE` corresponde a un paso de la presentación, en orden.
`[clic]` indica que hay que avanzar para que aparezca el siguiente elemento.
Duración estimada: 15 a 18 minutos, más preguntas.

Para editar: cambia el texto bajo cada clave y ejecuta `python build_deck.py && python build_onefile.py`.
No hace falta volver a renderizar las animaciones.

## Portada.0
*(Mientras aparecen las montañas, la quebrada y los sensores.)*

Buenos días. Gracias por el espacio. Hoy les quiero mostrar cómo va Aula SAMA, la guardiana virtual.

## Portada.1
*(Los sensores laten en bucle. Puedes hablar todo lo necesario aquí.)*

Les voy a contar qué hace hoy, cómo decide qué responder, qué encontramos al ponerla a prueba con 61 preguntas y qué decisiones necesitamos de ustedes para seguir.

## QUE_ES
La guardiana es un asistente educativo. Explica la gestión del riesgo con el material de SAMA y, lo más importante, dice de dónde sale cada respuesta.

[clic] Explica los fenómenos que monitorea SAMA, enseña a reconocer señales y a leer los niveles de alerta, y cita el documento, la imagen o el minuto del video.

[clic] Y tiene límites claros, que vienen del documento de definición del bot: no emite alertas, no evalúa predios, no inventa contactos y nunca reemplaza al 123.

## CORPUS
Hoy conoce 60 fuentes, partidas en 528 fragmentos. Un fragmento es un pedazo de texto de unas pocas frases, que es lo que la búsqueda encuentra.

[clic] La mayoría de las fuentes son documentos de Word y piezas gráficas de SAMA.

[clic] Pero cuatro PDF técnicos, del Servicio Geológico Colombiano y del USGS, aportan casi dos tercios de los fragmentos.

[clic] Nos preocupaba que esos PDF largos taparan los documentos cortos de SAMA. Las pruebas muestran que no pasa: cada pregunta encontró su fuente.

## Arquitectura.0
*(Aparece la fila de etapas y la pregunta.)*

Veamos cómo responde, con una pregunta real: «¿Qué es una avenida torrencial?». Arriba están las etapas por las que pasa; se van iluminando.

## Arquitectura.1
Primero, Claude clasifica la pregunta. Si es una emergencia, sale de inmediato el mensaje fijo con el 123. Si pregunta por el estado actual, un saludo o algo fuera de tema, responde breve o remite a los canales oficiales.

Las emergencias evidentes ni siquiera esperan al modelo: se detectan por palabras como «está sonando la alarma». Esta pregunta es educativa, así que sigue.

## Arquitectura.2
Ahora busca en los 528 fragmentos, de dos maneras a la vez. Una búsqueda por significado, que encuentra «avalancha» aunque el texto diga «avenida torrencial». Y otra por palabras exactas, útil para nombres y siglas.

Las dos listas se combinan en 25 candidatos.

## Arquitectura.3
Luego un segundo modelo, el reordenador, lee cada uno de esos 25 fragmentos junto a la pregunta y le da un puntaje de pertinencia. Solo quedan los seis mejores.

## Arquitectura.4
Aquí está la decisión más importante: ¿hay evidencia suficiente? Si el mejor fragmento llega a 0,75, responde. Si no, la guardiana no improvisa: dice que no tiene una fuente y orienta hacia los canales oficiales.

## Arquitectura.5
Claude recibe solo esos seis fragmentos y redacta la respuesta citando cada frase. Por eso cada línea lleva su número: el [1], el [2], el [3] corresponden a fragmentos concretos.

## Arquitectura.6
Antes de mostrarla hay una revisión automática que no depende del modelo. Si aparece un teléfono, una cifra o un enlace que no está en las fuentes, esa frase se borra. Lo mismo con frases como «ya envié su solicitud», garantías de seguridad o afirmar el estado actual de una alerta.

## Arquitectura.7
Y esta es la respuesta final, con sus fuentes. Tarda unos diez segundos, y cada cita lleva al documento, la imagen o el minuto exacto del video.

## Arquitectura.8
*(Bucle. Pausa para preguntas sobre el funcionamiento.)*

¿Alguna pregunta sobre cómo funciona antes de pasar a las pruebas?

## RUTAS
En resumen, la guardiana responde distinto según lo que le escriban. Esta tabla sale del documento de definición del bot del 21 de septiembre. Solo la ruta educativa, con evidencia suficiente, genera una respuesta nueva; las demás usan mensajes fijos o una frase breve.

## PROTECCIONES
Además, hay cinco protecciones que funcionan aunque el modelo se equivoque.

[clic] El detector de emergencias, que funciona incluso sin internet hacia la API.

[clic] La revisión contra la evidencia, que acabamos de ver.

[clic] Las frases prohibidas.

[clic] El respaldo si la API falla: nunca se queda la persona sin el 123.

[clic] Y límites de uso, para evitar abusos.

## PRUEBAS
Para saber si esto funciona, armamos 61 preguntas y las corrimos contra el sistema real, con los mismos modelos y datos de producción. 39 tienen respuesta en el material, sacadas de 22 fuentes; las demás prueban el comportamiento: emergencias, estado actual, temas sin material e intentos de saltarse las reglas.

[clic] Las 61 siguieron la ruta correcta.

[clic] Las 39 preguntas con material citaron la fuente que esperábamos.

[clic] Y después de una corrección que les cuento en un momento, ninguna frase correcta se borra por error.

[clic] Una respuesta con fuentes tarda unos 11 segundos.

## UMBRAL
Este gráfico muestra el puntaje del mejor fragmento para cada pregunta. Arriba, en cian, las que sí tienen material; abajo, en azul oscuro, las que no. La línea es el umbral de 0,75.

[clic] Las preguntas con material quedan todas a la derecha, entre 0,79 y 0,94, y casi todas las que no lo tienen, a la izquierda.

[clic] La excepción es el terremoto, con 0,80: el material de movimientos en masa menciona los sismos. Aun así, la respuesta fue correcta: aclaró que el material no cubre sismos y remitió a los canales oficiales. Con más preguntas reales podremos afinar este umbral con datos.

## CORRECCION
Las pruebas sirvieron para encontrar un error real. La revisión automática borraba frases buenas, porque tomaba el año del título de una fuente, como «SGC 2017», por una cifra inventada. Y al borrar media frase dejaba textos pegados como este.

Ya está corregido: ahora el título cuenta como respaldo y cada frase se revisa completa. Pasamos de 4 respuestas recortadas a ninguna.

[clic] Quedan dos hallazgos para decidir con ustedes. En 3 de 39 respuestas se cuela el «tú» de los textos fuente.

[clic] Y si alguien pide el teléfono del DAGRAN para reportar una grieta, hoy recibe el mensaje de emergencia con el 123. ¿Es lo que queremos?

## DESPLIEGUE
Hoy la guardiana funciona en un servidor de Google Cloud. Los fragmentos y la búsqueda están en Qdrant Cloud, y el registro de fuentes y los archivos originales en Supabase. Los modelos se usan por API.

[clic] Como todo está en la nube, se puede trabajar desde cualquier equipo.

[clic] Se entra por dirección IP, sin dominio ni HTTPS. Para probar con el equipo es suficiente.

[clic] Lo pendiente es que el servidor vuelva a arrancar solo si la máquina se reinicia.

## DECISIONES
Lo que más falta no es código, son decisiones de ustedes.

[clic] Los textos oficiales para emergencias y las líneas de ayuda para crisis que no son de riesgo.

[clic] Fuentes para los temas sin cubrir, y la imagen definitiva de la guardiana.

[clic] La voz definitiva y si adaptamos las citas al «usted».

[clic] Y antes de guardar cualquier pregunta de las personas, una política de datos.

## SIGUIENTES
Por el lado técnico, cuatro frentes.

[clic] Ampliar las pruebas a unas 100 preguntas, idealmente con preguntas reales de la comunidad.

[clic] Que la búsqueda tenga en cuenta la vigencia de cada fuente.

[clic] Memoria de conversación que no se pierda.

[clic] Y la operación del servidor: reinicio automático y, si se abre al público, dominio con HTTPS.

## GRACIAS
Muchas gracias. Quedo atento a sus preguntas y comentarios.
