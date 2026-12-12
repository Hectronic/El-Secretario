<p align="center">
  <img src="logo.png" alt="El Secretario Logo" width="200"/>
</p>

# El Secretario

El Secretario ye una ferramienta intelixente de trescripción y organización d'audio diseñada p'ayudate a xestionar les tos grabaciones y notes de manera eficiente. Aprovecha modelos avanzaos d'IA pa la trescripción, diarización y gueta semántica, permitiéndote alcontrar y interactuar fácilmente col to conteníu d'audio.

## Carauterístiques

- **Importación d’audio por arrastre**: Suelta un ficheru d’audio local compatible sobre la ventana principal pa copialu, guardalu y entamar la trescripción al momentu.
- **Historial d’amplitú en direuto**: La pantalla de grabación amuesa una onda colos niveles recientes d’audio, sigue la paleta actual y esvanézse hasta’l silenciu al pausar.
- **Grabación ya Importación d'Audio**: Graba audio direutamente na aplicación o importa archivos esistentes.
- **Guardían de seguridá de grabación**: Consulta l'indicador de grabación col iconu de l'aplicación na bandexa del sistema cuando tea disponible; pausa, anueva, fina/guarda o encancela con seguridá; recibe avisos configurables por duración o silenciu y activa opcionalmente la parada dempués d'un avisu de silenciu.
- **Edición de grabaciones**: Abre una grabación nuna segunda pestaña d'edición, recorta segmentos d'audio y torna a trescribir automáticamente'l clip editáu. El primer recorte caltién una copia `.orig` del archivu orixinal.
- **Trescripción y Diarización**: Trescribe audio automáticamente, copia la trescripción completa con un clic ya identifica distintos falantes (diarización) usando backends llocales de Whisper, `sherpa-onnx` y pyannote.audio.
- La diarización d'audios llargos amenorga les ventanes repetíes ya indexa los turnos una sola vez; pyannote usa lotes CUDA adaptativos si CUDA ta disponible y `force_cpu` ta desactiváu, y reintenta en CPU namás tres un fallu d'execución de CUDA.
- **Gueta Intelixente (RAG)**: Usa Xeneración Aumentada por Recuperación (RAG) pa charrar coles tos grabaciones y alcontrar información específica. Soporta Google Gemini y **Ollama** pa execución llocal.
- **Ventanes de Chat Flexibles**: Los chats pueden quedar como pestañes normales, movese a la barra flotante y minimizase en fiches compactes pa restauralos rápido.
- **Contéutu del Chat na Barra Llateral**: Cuando una pestaña de chat ta activa, edita los sos rexistros, feches, etiquetes y cuadernos dende la barra llateral derecha. **Editar contéutu** abre esa seición; al cambiar de chat cárgase'l so propiu contéutu. Los chats flotantes abren un editor temporal.
- **Cuadernos y Coleiciones**: Organiza les tos grabaciones en cuadernos y coleiciones. Accede a elles direutamente dende la barra llateral.
- **Vista de Calendariu**: Esplora les tos grabaciones per fecha.
- **Pomodoro y llinia temporal**: Usa los botones llaterales pa midir sesiones de concentración, pausales o terminales primero d'hora, tomar notes de testu o audio con títulu y revisar l'actividá por fecha y etiquetes. La sesión dura 25 minutos por defeutu; les pauses curtia y llarga duren 5 y 15 minutos y pueden axustase na pestaña Pomodoro. La trescripción de notes d'audio ye opcional y usa'l backend configuráu.

Welcome tamién ufierta **Entamar Pomodoro** pa entamar con un clic una sesión cola duración guardada; si yá hai una sesión o pausa activa, abre esi mesmu temporizador y amuesa'l so estáu. Les notes tán xunto al reló: entama a escribir pa guardales automáticamente, usa **Nota nueva** pa otra idea y seleiciona una nota pa editala. El títulu ye opcional: asígnense `Nota #1`, `Nota #2` y sucesivos na sesión; Ctrl+Intro guarda darréu. La configuración y les pauses siguen desplegables, y la zona central desplázase mientres el reló sigue visible. El Timeline xeneral axunta Pomodoros, aconceyamientos, notes y referencies a resúmenes diarios y selmanales guardaos. La busca xeneral atopa títulos y etiquetes de Pomodoro, conteníu de notes y resúmenes; el chat permite amestar esplícitamente un Pomodoro y les sos notes como contestu.
- **Reuniones recurrentes**: Guarda plantilles locales diaries, selmanales o mensuales con zona horaria, avisos, títulu/etiquetes, duración y vista per fecha. Cada avisu permite entamar una grabación preparada, aplazar, descartar o abrir detalles; l'audiu namás empieza al escoyer entamar. Nun hai sincronización con calendarios esternos nin avisos en segundu planu cuando l'aplicación ta zarrada.
- **Ferramientes Unificaes**: Llimpieza d'almacenamientu, procesamientu per llotes y esportación/importación de datos nuna sola pestaña.
- **Tema Personalizable**: Sofitu pa temes Claru, Escuru y del Sistema.

- **Cola de xeres**: Consulta'l progresu actual y los trabayos n'espera, peñera resultaos o activida detallada y abre les grabaciones relacionaes. Los pendientes guárdense y pueden entamase tres reaniciar; l'historial d'activida llimítase a la sesión actual.

## Arquitectura y Specs

- Notes d'arquitectura: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- Guía d'arquitectura: [docs/ARCHITECTURE_GUIDE.md](docs/ARCHITECTURE_GUIDE.md)
- Rexistru de funcionalidaes en Spec Kit: [specs/README.md](specs/README.md)
- Peticiones ordenaes y funcionalidá actual: [REQUESTS](specs/REQUESTS.md) · [CURRENT](specs/CURRENT.md)

El títulu de la sesión sigue visible y guárdase al editalu. La zona de notes axunta les aiciones de crear, grabar y guardar; l'audiu recibe un nome automáticu editable y amuesa cuándo ta grabando. Les sesiones Pomodoro apaecen nel historial llateral, ábrense en llingüetes reutilizables y puen marcases como favorites o desaniciase con confirmación. Al desaniciar una sesión completada consérvense les notes. Al xenerar el resume diariu inclúyense les sesiones completaes y les sos notes xunto a los resúmenes de grabaciones, inclusive en díes ensin grabaciones. Los resúmenes esistentes puen rexenerase pa incluyir sesiones posteriores.

Al llegar a cero un intervalu de concentración o una pausa curtia o llarga, Pomodoro emite un soníu curtiu que se pue desactivar en Axustes → Automatización y notificaciones. Al terminar un Pomodoro, l'estáu amuésase na aplicación anque nun haya avisos na bandexa. Si l'aplicación se zarra durante una sesión, nel siguiente entamu dexa completala, anovala o descartala. La llinia temporal escuende les pauses hasta activar **Show breaks**.

## Instalación

1.  **Clonar el repositoriu:**
    ```bash
    git clone https://github.com/hector/secretario.git
    cd secretario
    ```

2.  **Crear un entornu virtual:**
    ```bash
    python3 -m venv venv
    source venv/bin/activate
    ```

3.  **Instalar dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Instalar dependencies del sistema (Linux):**
    Ye posible que necesites instalar les biblioteques `ffmpeg` y `portaudio`.
    ```bash
    sudo apt-get install ffmpeg portaudio19-dev
    ```

    > **Usuarios de Windows:** Por favor consultái la [Guía d'Instalación pa Windows](docs/INSTALL_WINDOWS_AST.md).
    > Usái Python `3.12` (recomendáu) o `3.11`. Python `3.14` nun ye compatible anguaño con dependencies de ML fixaes como `torch==2.5.1`.

## Configuración

Settings agrupa los controles arriba, separta les categoríes y adapta el contraste de les ayudes a los temes claru y escuru. Al redimensionar, caltién xuntes les opciones y les sos aiciones. Les ventanes estreches usen un selector de categoría pa dexar tol anchu a los controles. Les descripciones axústense tamién con fontes de sistema más grandes.

Pa utilizar dafechu les funciones d'El Secretario, deberás configurar los tokens d'API. Pues facelo fácilmente al traviés del botón **🔧 Settings** na pantalla de Bienvenida, o manualmente na configuración de l'aplicación.

Les categoríes de Settings son **Appearance & language** (apariencia y llingua),
**Recording & devices** (grabación y preseos), **Transcription & speakers**
(trescripción y falantes), **AI & chat**, **Search & knowledge**,
**Automation & notifications** ya **Integrations**. Busca por nome o por términos
como «micrófonu» o «GPU» y activa **Advanced settings** pa ver backends, cómputu,
RAG, instrucciones ya integraciones. Los cambios queden pendientes hasta escoyer
**Save settings** o **Discard changes**. La pantalla indica si cada opción
s'aplica al momentu, na siguiente xera o tres reaniciar; inicializar, recargar ya
indexar RAG siguen siendo aiciones esplícites.

1.  **Token de Hugging Face**: Requeríu pa la diarización de falantes (identificar quién ta falando).
    -   Crea un token en: [https://huggingface.co/settings/tokens](https://huggingface.co/settings/tokens)
    -   Asegúrate de tener aceptaes les condiciones d'usuariu de [`pyannote/speaker-diarization-3.1`](https://huggingface.co/pyannote/speaker-diarization-3.1) y [`pyannote/segmentation-3.0`](https://huggingface.co/pyannote/segmentation-3.0).
    - N’Axustes → Transcripción y falantes, usa **Comprobar diarización** pa comprobar el token introducíu y l’accesu al modelu. Guarda los cambios del token enantes de trescribir. Si falla la diarización, caltiénse la trescripción y la grabación amuesa un avisu con accesu a axustes. La comprobación nun executa inferencia nin comprueba la GPU.

2.  **Clave API de Gemini**: Requerida por defeutu pa les funciones del Asistente d'IA (chat).
    -   Llogra la to clave API en: [https://aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

3.  **Ollama**: (Opcional) Alternativa pa les funciones del Asistente d'IA si prefieres executar modelos llocalmente.
    -   Instala [Ollama](https://ollama.com/) nel to sistema.
    -   Asegúrate de que'l servidor d'Ollama tea funcionante antes d'entamar l'aplicación.
    -   Pues seleicionar el to modelu llocal preferíu (ex. `llama3`, `mistral`) en **Axustes -> IA y chat**.

4.  **Sherpa-ONNX**: (Opcional) Backend alternativu de trescripción llocal.
    -   Instala les dependencies de `requirements.txt` pa disponer del paquete Python `sherpa-onnx`.
    -   Descarga un modelu offline compatible nun direutoriu llocal, por exemplu `models/sherpa-onnx`.
    -   Configura la ruta del modelu y el so tipu en **Axustes -> Trescripción y falantes** si seleiciones `sherpa-onnx` como opción de trescripción.
    -   Si falta'l modelu llocal configuráu, El Secretario pue descargar automáticamente nel primer usu l'archivu oficial por defeutu `sherpa-onnx-whisper-tiny`.

## Usu

1.  **Executar l'aplicación:**
    ```bash
    ./run.sh
    ```

2.  **Entamar Grabación**: Fai clic nel iconu del micrófonu pa entamar a grabar.
3.  **Importar Audio**: Usa'l botón d'importar p'añader archivos d'audio esistentes.
4.  **Chat**: Abre una grabación o una coleición pa entamar a charrar colos tos datos.
    Les fontes apaecen xunto a la so respuesta y queden zarraes hasta que les abras.
5.  **Editar Grabaciones**: Fai clic derechu sobre una grabación nel historial o nuna pestaña abierta y escueye la opción pa duplicar l'editor. Usa los controles d'**Audio Edit** pa marcar entamu y fin, recortar el clip y dexar que l'aplicación lo vuelva a trescribir.
6.  **Contéutu del Chat na Barra Llateral**: Cuando una pestaña de chat ta activa, edita'l so contéutu na barra llateral derecha. **Editar contéutu** abre esa seición; al cambiar de pestaña amuésase'l contéutu del chat escoyíu. Los chats flotantes abren un editor temporal.

**Nota:** l'editor actual usa marcadores de tiempu (`entamu`/`fin`) y botones pa fixar el puntu de reproducción. Entá nun ufierta una selección por waveform nin una llinia de tiempu arrastrable.

## Executar Pruebes

Executa les pruebes col entornu virtual del proyectu pa evitar diferencies col Python global:

```bash
./venv/bin/pip install -r requirements.txt
./venv/bin/python -m pytest -q
```

Tamién puedes usar:

```bash
./run_with_test.sh
```

GitHub Actions executa automáticamente esta suite completa en Ubuntu, Windows y macOS en cada pull request.

## Estabilidá de trescripción en Windows

- En Windows, la trescripción agora reintenta automáticamente con perfiles de backend más seguros cuando'l subprocesu aisláu de Whisper se cai (por exemplu, códigu de salida `3221225477`).
- Si falla un perfil CUDA, El Secretario camuda automáticamente a perfiles de CPU enantes de reportar error.
- Si los fallos nativos persisten, El Secretario reintenta automáticamente con modelos Whisper más pequeños (`large-v3` -> `medium` -> `base`).
- Les dependencies fixen `ctranslate2<4.7` en Windows pa evitar crashes nativos conocíos en versiones más nueves.
- Si tolos intentos con faster-whisper se cayen en Windows, El Secretario usa un fallback de compatibilidá con `openai-whisper`.
- El backend de trescripción pue configurase en Ajustes (`auto`, `faster-whisper`, `openai-whisper`).
- El selector compartíu de trescripción ta unificáu en tola aplicación y agora tamién soporta `sherpa-onnx` pa inferencia totalmente llocal.
- Los axustes de Sherpa-ONNX tamién soporten autodescarga del modelu nel primer usu y una URL d'archivu configurable.
- Cuando un fallback funciona, El Secretario guarda automáticamente nos Ajustes la configuración de trescripción que funcionó.
- faster-whisper usa detección de voz pa saltar silencios llargos y un beam size de 3 pa acelerar la inferencia; los trabayos siguen aisllaos en subprocesos cancelables.
- L'autoindexáu RAG pue configurase n'Ajustes (`auto_index_rag`) y ta activáu por defeutu (`true`).
- En Windows, les operaciones d'indexáu/gueta RAG aíllense en subprocesos por defeutu pa amenorgar crashes nativos de Chroma.
- La pestaña Welcome agora adáptase meyor a pantalles de Windows con poca altura, con mou compactu automáticu y scroll vertical cuando fai falta.
- La pestaña Recording in Progress agora tamién s'adapta a pantalles con poca altura con scroll vertical y mou compactu automáticu.

## Esportación/Importación de Datos

El Secretario permítete esportar tolos tos datos (grabaciones, trescripciones, cuadernos, sesiones de chat) a un archivu JSON ya importarlos n'otra instalación.

### Esportar Datos
1. Fai clic en **⚙️ Tools** dende la pantalla de Bienvenida
2. Ve a la pestaña **📦 Data**
3. Fai clic en **Export All Data** y escueye una ubicación

**Nota:** Los archivos d'audio NUN s'esporten, namás les trescripciones y metadatos.

### Importar Datos
1. Ve a **⚙️ Tools** → pestaña **📦 Data**
2. Fai clic en **Import Data** y seleiciona un archivu JSON esportáu
3. El sistema detectará y omitirá automáticamente los duplicaos

## Llicencia

Esti proyeutu ta licenciáu baxo la Llicencia Pública Xeneral GNU v3.0 - consulta l'archivu [LICENSE](LICENSE) pa más detalles.

## Copyright

Copyright (C) 2026 Héctor Álvarez López <hectoralvarez.me>
