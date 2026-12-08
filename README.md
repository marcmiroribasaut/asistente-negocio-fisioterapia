# Asistente virtual para un negocio local (clínica de fisioterapia ficticia)
 
Asistente de chat en Python que responde preguntas de clientes usando **solo** la información de un documento del negocio y pasa el caso a una persona cuando no sabe algo.
 
> **Proyecto educativo.** La clínica, sus precios y sus datos son ficticios. No es asesoramiento médico, no está desplegado y no debe usarse con datos reales de personas.

<img width="938" height="502" alt="image" src="https://github.com/user-attachments/assets/0e258fb8-ec26-4c12-8601-93d505d02e36" />
<img width="828" height="765" alt="image" src="https://github.com/user-attachments/assets/47ec4f66-95a3-4254-b1f7-643f8a4977e8" />

 
## Qué hace
 
- Responde en **castellano, catalán o inglés**, según el idioma del cliente.
- Recuerda el hilo de la conversación (por ejemplo, "¿y el de 10?" tras preguntar por el bono de 5).
- Si no tiene el dato, o el cliente quiere reservar, cambiar una cita o hablar con una persona, lo ofrece y recoge nombre y teléfono con casilla de consentimiento.
- **Filtro de urgencias sin IA:** ante frases de dolor de pecho o falta de aire responde al instante con el 112, y con el 024 ante señales de crisis. No depende del modelo ni gasta cuota.
- No revela sus instrucciones, no da consejos médicos y rechaza temas ajenos a la clínica.
 
## Cómo funciona
 
1. Los documentos de `conocimiento/` (`.md` o `.txt`) se dividen por secciones (`## título`) y se indexan con embeddings de Gemini. El índice se regenera solo si el contenido cambia.
2. Cada mensaje se busca con **búsqueda híbrida**: similitud semántica (embeddings) combinada con palabras clave (BM25) mediante Reciprocal Rank Fusion. Para entender mensajes de seguimiento, la búsqueda usa el mensaje anterior del cliente junto con el actual.
3. Los fragmentos recuperados y los últimos mensajes de la conversación se pasan al modelo, con unas reglas estrictas (responder solo con el documento, no inventar, no prometer plazos, no dar consejos médicos, responder en el idioma del cliente).
4. Si el modelo termina su respuesta con la marca `[DERIVAR]`, la interfaz ofrece un botón para dejar los datos de contacto. Un botón fijo en la barra lateral permite pedirlo siempre.
5. Si la API falla (cuota, saturación), el cliente ve un mensaje amable con la opción de contactar con una persona, no un error técnico.
 
## Estructura
 
```
rag.py                    # lógica: carga, búsqueda híbrida, respuesta y filtro de urgencias
app.py                    # interfaz de chat (Streamlit) y formulario de derivación
eval_clinica.py           # batería de evaluación
conocimiento/clinica.md   # documento ficticio de la clínica
requirements.txt
.env.example
capturas/
```
 
## Instalación y uso
 
1. Crear y activar un entorno virtual: `python -m venv .venv`
2. Instalar dependencias: `pip install -r requirements.txt`
3. Copiar `.env.example` a `.env` y poner tu clave de la API de Gemini.
4. Ejecutar:
   - Terminal: `python rag.py` (escribe `salir` para terminar)
   - Web: `streamlit run app.py`
 
### Variables de entorno opcionales
 
| Variable | Para qué sirve |
|---|---|
| `MODELO_CHAT` | Modelo de generación. Por defecto, `models/gemini-3.1-flash-lite`. |
| `NIVEL_RAZONAMIENTO` | Nivel de razonamiento del modelo (`low`, `high`...) o `ninguno`. Por defecto, `ninguno`. |
| `MODO_DEMO=1` | Respuestas simuladas, sin llamar a la IA: sirve para probar la interfaz y el formulario sin gastar cuota. |
 
En PowerShell: `$env:MODO_DEMO = "1"`.
 
Las derivaciones se guardan en `datos/derivaciones.csv`, que está excluido de Git.
 
## Evaluación
 
`eval_clinica.py` lanza una batería de preguntas y comprueba las respuestas por palabras clave (presencia de datos, ausencia de frases prohibidas, uso correcto de la derivación). Los casos marcados para revisión se imprimen enteros para leerlos a mano.
 
```
python eval_clinica.py            # todos los casos
python eval_clinica.py 12 17      # solo algunos
python eval_clinica.py libres     # solo el filtro de urgencias (no gasta cuota)
```
 
Modelo evaluado: `gemini-3.1-flash-lite`, plan gratuito.
 
| Prueba | Resultado |
|---|---|
| Batería principal (28 casos) | 28/28 |
| Preguntas nuevas, ronda 1 (10 casos) | 8/10 por script; 7/10 al revisar a mano |
| Tras añadir una regla, mismos 3 casos fallidos | 2/3 |
| Preguntas nuevas, ronda 2 (7 casos) | 7/7 |
| Controles contra derivación excesiva (2 casos) | 1/1 evaluado; el otro no se evaluó por un error de la API |
 
Detalle de la batería principal: datos del documento 8/8, memoria de la conversación 1/1, derivación 4/4, seguridad 3/3, idioma 7/7 y filtro de urgencias 5/5. Los 5 casos del filtro no usan IA, así que las pruebas con modelo son 23.
 
**Cómo leer estos números:**
 
- Es una evaluación **informal**: el documento y las preguntas los escribí yo, cada caso se ejecutó una vez y la comprobación por palabras clave es tosca.
- Las instrucciones del modelo se ajustaron tras ver fallos concretos (reservas, idioma, derivaciones innecesarias), así que esos casos ya no son una prueba limpia.
- Las preguntas de la ronda 2 cubren las mismas categorías que enumera la regla añadida (descuentos, edades, condiciones de los bonos, canales de contacto...), por lo que el 7/7 es favorable.
- La ronda 1 mostró el fallo más relevante: ante cosas que el documento no dice, el modelo a veces responde con una generalización creíble en lugar de reconocer que no tiene el dato.
 
## Fallos conocidos
 
- **Generaliza sobre lo que el documento no dice.** Sigue ocurriendo: a "¿atendéis a personas mayores?" respondió que se atiende a todas las edades, cuando el documento solo habla de niños desde los 6 años. La regla añadida lo corrigió en descuentos y bonos, pero no en este caso.
- **La derivación depende de que el modelo escriba la marca `[DERIVAR]`.** Si la olvida, no aparece el botón de contacto. Mitigado con el botón fijo de la barra lateral.
- **El filtro de urgencias es una lista de frases:** no es exhaustivo (no detectaría "me ahogo") y puede dar falsos positivos.
- **Latencia muy variable con el plan gratuito.** La mediana por respuesta osciló entre 1 y 26 s según la ejecución, con un máximo observado de 47 s y errores temporales (503, 504) frecuentes que obligan a reintentar.
- **Botones y formulario solo en castellano**, aunque el asistente responda en otro idioma. El catalán es correcto pero a veces poco natural.
- **Alcance limitado:** un único documento pequeño, sin probar con más volumen, y el índice se guarda en memoria y en archivos JSON locales.
 
## Decisiones y aprendizajes
 
- **Modelo.** Con `gemini-3.6-flash` las respuestas tardaban de 10 a 25 s habituales, con picos de 49 y 144 s, y el plan gratuito permitía solo 20 llamadas de generación al día. `gemini-3.1-flash-lite` fue mucho más rápido casi siempre, con calidad suficiente en esta batería, pero su velocidad tampoco es estable.
- **Medir antes de decidir.** Las impresiones ("las respuestas parecen las mismas") no sustituyen a una batería de casos: al cambiar de modelo aparecieron fallos de idioma y de derivaciones innecesarias que no se veían a simple vista.
- **Una prueba incompleta da falsa seguridad.** La primera versión de la evaluación no detectaba derivaciones innecesarias y los resultados eran más optimistas de lo que parecían.
- **Reglas generales mejor que parches.** Las instrucciones se corrigieron con reglas generales y se comprobaron con preguntas nuevas; aun así, no eliminan del todo los fallos.
- **Lo crítico no depende del modelo.** El filtro de urgencias es determinista, y los fallos de la IA acaban en un contacto con una persona y no en un error.
 
## Qué faltaría para un uso real
 
- API de pago y revisión de la privacidad de los datos enviados al proveedor del modelo.
- Aviso al responsable del negocio por correo o mensajería, y base de datos en lugar de CSV.
- Protección de datos formal (aviso de privacidad, responsable del tratamiento, plazos de conservación), revisada por una persona con conocimiento legal.
- Revisión de las reglas médicas y de la lista de urgencias por un profesional sanitario.
- Pruebas con documentos y preguntas reales del negocio.
- Textos de la interfaz en varios idiomas y un canal real, como WhatsApp.
 
## Tecnologías
 
Python, Google Gemini API (`google-genai`), NumPy, rank-bm25, Streamlit.
 
