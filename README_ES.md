<p align="center">
  <img src="logo.png" alt="El Secretario Logo" width="200"/>
</p>

# El Secretario

El Secretario es una herramienta inteligente de transcripción y organización de audio diseñada para ayudarte a gestionar tus grabaciones y notas de manera eficiente. Aprovecha modelos avanzados de IA para la transcripción, diarización y búsqueda semántica, permitiéndote encontrar e interactuar fácilmente con tu contenido de audio.

## Características

- **Importación de audio por arrastre**: Suelta un archivo de audio local compatible sobre la ventana principal para copiarlo, guardarlo e iniciar la transcripción al instante.
- **Historial de amplitud en directo**: La pantalla de grabación muestra una onda con los niveles recientes de audio, sigue la paleta actual y se desvanece hasta el silencio al pausar.
- **Grabación e Importación de Audio**: Graba audio directamente en la aplicación o importa archivos existentes.
- **Guardián de seguridad de grabación**: Consulta el indicador de grabación con el icono de la aplicación en la bandeja del sistema cuando esté disponible; pausa, reanuda, finaliza/guarda o cancela con seguridad; recibe avisos configurables por duración o silencio y activa opcionalmente la parada tras un aviso de silencio.
- **Acciones rápidas de la bandeja**: Inicia y controla grabaciones, crea notas de texto o audio, consulta la próxima reunión, gestiona sesiones Pomodoro y abre Timeline, Tasks o Settings. El menú refleja el estado actual; la configuración y los controles siguen disponibles en la aplicación cuando el escritorio no ofrece una bandeja utilizable.
- **Edición de grabaciones**: Abre una grabación en una segunda pestaña de edición, recorta segmentos de audio y vuelve a transcribir automáticamente el clip editado. El primer recorte conserva una copia `.orig` del archivo original.
- **Transcripción y Diarización**: Transcribe audio automáticamente, copia la transcripción completa con un clic e identifica diferentes hablantes (diarización) utilizando backends locales de Whisper, `sherpa-onnx` y pyannote.audio.
- La diarización de audios largos reduce las ventanas repetidas e indexa los turnos una sola vez; pyannote usa lotes CUDA adaptativos si CUDA está disponible y `force_cpu` está desactivado, y reintenta en CPU solo tras un fallo de ejecución de CUDA.
- **Búsqueda Inteligente (RAG)**: Utiliza Generación Aumentada por Recuperación (RAG) para chatear con tus grabaciones y encontrar información específica. Soporta Google Gemini y **Ollama** para ejecución local.
- **Ventanas de Chat Flexibles**: Los chats pueden quedarse como pestañas normales, moverse a la barra flotante y minimizarse en fichas compactas para restaurarlos rápido.
- **Contexto del chat en la barra lateral**: Cuando una pestaña de chat está activa, edita sus registros, fechas, etiquetas y libretas desde la barra lateral derecha. **Editar contexto** abre esa sección; al cambiar de chat se carga su propio contexto. Los chats flotantes abren un editor temporal.
- **Libretas y Colecciones**: Organiza tus grabaciones en libretas y colecciones. Accede a ellas directamente desde la barra lateral.
- **Vista de Calendario**: Explora tus grabaciones por fecha.
- **Pomodoro y timeline**: Usa los botones laterales para medir sesiones de concentración, pausarlas o terminarlas antes, tomar notas de texto o audio con título y revisar la actividad por fecha y etiquetas. La sesión dura 25 minutos por defecto; los descansos corto y largo duran 5 y 15 minutos y se pueden ajustar en la pestaña Pomodoro. La transcripción de notas de audio es opcional y utiliza el backend configurado.

Welcome también ofrece **Iniciar Pomodoro** para comenzar con un clic una sesión con la duración guardada; si ya hay una sesión o descanso activo, abre ese mismo temporizador y muestra su estado. Las notas están junto al reloj: empieza a escribir para guardarlas automáticamente, usa **Nueva nota** para otra idea y selecciona una nota para editarla. El título es opcional: se asignan `Nota #1`, `Nota #2` y sucesivos dentro de la sesión; Ctrl+Intro guarda al instante. La configuración y los descansos siguen desplegables, y la zona central se desplaza mientras el reloj permanece visible. El Timeline general reúne Pomodoros, reuniones, notas y referencias a resúmenes diarios y semanales guardados. La búsqueda general encuentra títulos y etiquetas de Pomodoro, contenido de notas y resúmenes; el chat permite añadir explícitamente un Pomodoro y sus notas como contexto.
- **Reuniones recurrentes**: Guarda plantillas locales diarias, semanales o mensuales con zona horaria, recordatorios, título/etiquetas, duración y vista por fecha. Cada aviso permite iniciar una grabación preparada, posponer, descartar o abrir detalles; el audio solo comienza al elegir iniciar. No hay sincronización con calendarios externos ni recordatorios en segundo plano cuando la aplicación está cerrada.
- **Herramientas Unificadas**: Limpieza de almacenamiento, procesamiento por lotes y exportación/importación de datos en una sola pestaña.
- **Tema Personalizable**: Soporte para temas Claro, Oscuro y del Sistema.

- **Cola de tareas**: Consulta el progreso actual y los trabajos en espera, filtra resultados o actividad detallada y abre las grabaciones relacionadas. Los pendientes se guardan y pueden iniciarse tras reiniciar; el historial de actividad se limita a la sesión actual.

## Arquitectura y Specs

- Notas de arquitectura: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Guía de arquitectura: [docs/ARCHITECTURE_GUIDE.md](docs/ARCHITECTURE_GUIDE.md)
- Registro de funcionalidades en Spec Kit: [specs/README.md](specs/README.md)
- Peticiones ordenadas y funcionalidad actual: [REQUESTS](specs/REQUESTS.md) · [CURRENT](specs/CURRENT.md)

El título de la sesión permanece visible y se guarda al editarlo. La zona de notas agrupa las acciones de crear, grabar y guardar; el audio recibe un nombre automático editable y muestra cuándo está grabando. Las sesiones Pomodoro aparecen en el historial lateral, se abren en pestañas reutilizables y se pueden marcar como favoritas o borrar con confirmación. Al borrar una sesión completada se conservan sus notas. Al generar el resumen diario se incluyen las sesiones completadas y sus notas junto a los resúmenes de grabaciones, incluso en días sin grabaciones. Los resúmenes existentes se pueden regenerar para incluir sesiones posteriores.

Al llegar a cero un intervalo de concentración o un descanso corto o largo, Pomodoro emite un sonido breve que se puede desactivar en Ajustes → Automatización y notificaciones. Al terminar un Pomodoro, el estado se muestra en la aplicación aunque no haya notificaciones de bandeja. Si la aplicación se cierra durante una sesión, en el siguiente inicio permite completarla, reanudarla o descartarla. El timeline oculta los descansos hasta activar **Show breaks**.

## Instalación

1.  **Clonar el repositorio:**
    ```bash
    git clone https://github.com/hector/secretario.git
    cd secretario
    ```

2.  **Crear un entorno virtual:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Instalar dependencias:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Instalar dependencias del sistema (Linux):**
    Es posible que necesites instalar las bibliotecas `ffmpeg` y `portaudio`.
    ```bash
    sudo apt-get install ffmpeg portaudio19-dev
    ```

    > **Usuarios de Windows:** Por favor consultad la [Guía de Instalación para Windows](docs/INSTALL_WINDOWS_ES.md).
    > Usad Python `3.12` (recomendado) o `3.11`. Python `3.14` no es compatible actualmente con dependencias de ML fijadas como `torch==2.5.1`.

## Configuración

Settings agrupa los controles arriba, separa las categorías y adapta el contraste de las ayudas a los temas claro y oscuro. Al redimensionar, mantiene juntas las opciones y sus acciones. Las ventanas estrechas usan un selector de categoría para dejar todo el ancho a los controles. Las descripciones se ajustan también con fuentes de sistema más grandes.

Para utilizar plenamente las funciones de El Secretario, deberás configurar los tokens de API. Puedes hacerlo fácilmente a través del botón **🔧 Settings** en la pantalla de Bienvenida, o manualmente en la configuración de la aplicación.

Las categorías de Settings son **Appearance & language** (apariencia e idioma),
**Recording & devices** (grabación y dispositivos), **Transcription & speakers**
(transcripción y hablantes), **AI & chat**, **Search & knowledge**,
**Automation & notifications** e **Integrations**. Busca por nombre o por
términos como «micrófono» o «GPU» y activa **Advanced settings** para ver los
backends, el cálculo, RAG, las instrucciones y las integraciones. Los cambios
quedan pendientes hasta elegir **Save settings** o **Discard changes**. La
pantalla indica si cada opción se aplica al instante, en la siguiente tarea o
tras reiniciar; inicializar, recargar e indexar RAG siguen siendo acciones explícitas.

1.  **Token de Hugging Face**: Requerido para la diarización de hablantes (identificar quién está hablando).
    -   Crea un token en: [https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
    -   Asegúrate de haber aceptado las condiciones de uso de [`pyannote/speaker-diarization-3.1`](https://huggingface.co/pyannote/speaker-diarization-3.1) y [`pyannote/segmentation-3.0`](https://huggingface.co/pyannote/segmentation-3.0).
    - En Ajustes → Transcripción y hablantes, usa **Comprobar diarización** para comprobar el token introducido y el acceso al modelo. Guarda los cambios del token antes de transcribir. Si falla la diarización, se conserva la transcripción y la grabación muestra un aviso con acceso a ajustes. La comprobación no ejecuta inferencia ni verifica la GPU.

2.  **Clave API de Gemini**: Requerida por defecto para las funciones del Asistente de IA (chat).
    -   Obtén tu clave API en: [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

3.  **Ollama**: (Opcional) Alternativa para las funciones del Asistente de IA si prefieres ejecutar modelos localmente.
    -   Instala [Ollama](https://ollama.com/) en tu sistema.
    -   Asegúrate de que el servidor de Ollama esté funcionando antes de iniciar la aplicación.
    -   Puedes seleccionar tu modelo local preferido (ej. `llama3`, `mistral`) en **Ajustes -> IA y chat**.

4.  **Sherpa-ONNX**: (Opcional) Backend alternativo de transcripción local.
    -   Instala las dependencias de `requirements.txt` para disponer del paquete Python `sherpa-onnx`.
    -   Descarga un modelo offline compatible en un directorio local, por ejemplo `models/sherpa-onnx`.
    -   Configura la ruta del modelo y su tipo en **Ajustes -> Transcripción y hablantes** si seleccionas `sherpa-onnx` como opción de transcripción.
    -   Si falta el modelo local configurado, El Secretario puede descargar automáticamente en el primer uso el archivo oficial por defecto `sherpa-onnx-whisper-tiny`.

## Uso

1.  **Ejecutar la aplicación:**
    ```bash
    ./run.sh
    ```

2.  **Iniciar Grabación**: Haz clic en el icono del micrófono para comenzar a grabar.
3.  **Importar Audio**: Usa el botón de importar para añadir archivos de audio existentes.
4.  **Chat**: Abre una grabación o una colección para comenzar a chatear con tus datos.
    El chat muestra el contexto seleccionado antes de enviar. Usa **Enter** para
    enviar y **Mayús+Enter** para añadir una línea; las sugerencias solo rellenan
    el editor. Puedes cancelar peticiones, reintentar o editar las fallidas, y
    copiar respuestas y hacer preguntas de seguimiento. Las fuentes aparecen
    junto a su respuesta y permanecen plegadas hasta que las abras.
    Busca sesiones guardadas por título o contenido desde la barra lateral.
5.  **Editar Grabaciones**: Haz clic derecho sobre una grabación en el historial o en una pestaña abierta y elige la opción para duplicar el editor. Usa los controles de **Audio Edit** para marcar inicio y fin, recortar el clip y dejar que la app lo vuelva a transcribir.
6.  **Contexto del Chat en la Barra Lateral**: Cuando una pestaña de chat está activa, edita su contexto en la barra lateral derecha. **Editar contexto** abre esa sección; al cambiar de pestaña se muestra el contexto del chat seleccionado. Los chats flotantes abren un editor temporal.

**Nota:** el editor actual usa marcadores de tiempo (`inicio`/`fin`) y botones para fijar el punto de reproducción. Todavía no incluye una forma de selección por waveform ni una línea de tiempo arrastrable.

## Ejecutar Pruebas

Ejecuta las pruebas con el entorno virtual del proyecto para evitar diferencias con el Python global:

```bash
./venv/bin/pip install -r requirements.txt
./venv/bin/python -m pytest -q
```

También puedes usar:

```bash
./run_with_test.sh
```

GitHub Actions ejecuta automáticamente esta suite completa en Ubuntu, Windows y macOS en cada pull request.

## Estabilidad de transcripción en Windows

- En Windows, la transcripción ahora reintenta automáticamente con perfiles de backend más seguros cuando el subproceso aislado de Whisper se cae (por ejemplo, código de salida `3221225477`).
- Si falla un perfil CUDA, El Secretario cambia automáticamente a perfiles de CPU antes de reportar error.
- Si los fallos nativos persisten, El Secretario reintenta automáticamente con modelos Whisper más pequeños (`large-v3` -> `medium` -> `base`).
- Las dependencias fijan `ctranslate2<4.7` en Windows para evitar crashes nativos conocidos en versiones más nuevas.
- Si todos los intentos con faster-whisper se caen en Windows, El Secretario usa un fallback de compatibilidad con `openai-whisper`.
- El backend de transcripción se puede configurar en Ajustes (`auto`, `faster-whisper`, `openai-whisper`).
- El selector compartido de transcripción está unificado en toda la aplicación y ahora también soporta `sherpa-onnx` para inferencia totalmente local.
- Los ajustes de Sherpa-ONNX también soportan autodescarga del modelo en el primer uso y una URL de archivo configurable.
- Cuando un fallback funciona, El Secretario guarda automáticamente en Ajustes la configuración de transcripción que funcionó.
- faster-whisper usa detección de voz para saltarse silencios largos y un beam size de 3 para acelerar la inferencia; los trabajos siguen aislados en subprocesos cancelables.
- El autoindexado RAG se puede configurar en Ajustes (`auto_index_rag`) y está activado por defecto (`true`).
- En Windows, las operaciones de indexado/búsqueda RAG se aíslan en subprocesos por defecto para reducir crashes nativos de Chroma.
- La pestaña Welcome ahora se adapta mejor a pantallas de Windows con poca altura, con modo compacto automático y scroll vertical cuando hace falta.
- La pestaña Recording in Progress ahora también se adapta a pantallas con poca altura con scroll vertical y modo compacto automático.

## Exportación/Importación de Datos

El Secretario te permite exportar todos tus datos (grabaciones, transcripciones, libretas, sesiones de chat) a un archivo JSON e importarlos en otra instalación.

### Exportar Datos
1. Haz clic en **⚙️ Tools** desde la pantalla de Bienvenida
2. Ve a la pestaña **📦 Data**
3. Haz clic en **Export All Data** y elige una ubicación

**Nota:** Los archivos de audio NO se exportan, solo las transcripciones y metadatos.

### Importar Datos
1. Ve a **⚙️ Tools** → pestaña **📦 Data**
2. Haz clic en **Import Data** y selecciona un archivo JSON exportado
3. El sistema detectará y omitirá automáticamente los duplicados

## Licencia

Este proyecto está licenciado bajo la Licencia Pública General GNU v3.0 - consulta el archivo [LICENSE](LICENSE) para más detalles.

## Copyright

Copyright (C) 2026 Héctor Álvarez López <hectoralvarez.me>
