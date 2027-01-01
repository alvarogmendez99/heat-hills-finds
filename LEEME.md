# Heat Hills Club | Finds

Cada seis horas pide a eBay (Alemania, Francia, Italia y España) los coches buscados, con la foto del anuncio, y rehace la web.

## Puesta en marcha

1. **eBay.** Date de alta en https://developer.ebay.com y crea unas claves de **Production**. Antes de activarlas, eBay pregunta por los avisos de cierre de cuentas: lee esa pantalla y pide la exención solo si cumples lo que dice. Este programa no guarda datos de vendedores ni de compradores, solo el número de cada anuncio, su precio y sus fechas.
2. **GitHub.** Crea un repositorio **público** llamado `heat-hills-finds` y sube todos estos archivos, incluida la carpeta oculta `.github`.
3. **Claves.** En el repositorio: Settings > Secrets and variables > Actions > New repository secret. Crea dos: `EBAY_ID` (App ID) y `EBAY_SECRET` (Cert ID). No las pongas en ningún archivo ni las mandes por chat.
   **Alertas por correo, para tener fotos de más portales.** Crea una cuenta de Gmail solo para esto, activa la verificación en dos pasos y saca una contraseña de aplicación. Guarda dos secretos más: `CORREO` (la dirección) y `CORREO_CLAVE` (esa contraseña). Después crea en cada portal una alerta por modelo con esa cuenta y activa los avisos por correo. No uses tu correo personal: el programa lee toda la bandeja de entrada.
4. **Web.** Settings > Pages > Source: **GitHub Actions**.
5. **Primera vez.** Actions > Actualizar Finds > Run workflow.

La dirección será `https://TU-USUARIO.github.io/heat-hills-finds/`. La puede abrir cualquiera que la tenga; los buscadores no deberían mostrarla.

## Valor de venta en España

La tabla `VENTA` de `plantilla.html` tiene los precios que se pedían en anuncios españoles el 31/12/2026. No se actualiza sola: repásala cada pocos meses. Al precio pedido se le quita un 10 % de regateo (`REGATEO`) y se ajusta por kilómetros: desde 200.000 km un 10 % menos, desde 250.000 un 20 % y desde 300.000 un 30 %, con más presupuesto de puesta a punto. Son porcentajes estimados, no medidos.

## Qué coches se enseñan

De entrada salen solo los coches con margen: precio de venta estimado en España menos lo que cuesta traerlos, matricularlos y ponerlos a punto. Verde fuerte, hay margen hasta en el cálculo prudente. Verde claro, margen justo: puede salir a cero. Tres por modelo como mucho; de Peugeot, Renault y Citroën, uno por modelo y dos por marca. Al buscar por texto sale todo. Los topes están en `plantilla.html`: `TOPE_FRANCES` y `TOPE_MODELO`.

## Viabilidad

Cada ficha hace dos cuentas, prudente y favorable, hasta el beneficio neto. Incluyen el IRPF del ahorro (19 % hasta 6.000 € y 21 % después) y, en la prudente, un año de impuesto de circulación. La viabilidad mira siete condiciones, en `V.ck` dentro de `plantilla.html`. «Viable» exige las siete; «Prometedor», ganar también en el caso prudente; «Muy justo», ganar solo de media. Si el modelo se vendió mucho con volante a la derecha y el anuncio no lo aclara, el coche va a «sin volante confirmado» y no sale en verde. No incluye el IVA ni la cuota de autónomo de quien revende como negocio.

## Coste puesto en Barcelona

La valoración compara lo que cuesta cada coche ya matriculado: transporte, impuesto de matriculación, ficha e ITV, histórico si tiene 30 años y es original, legalizar cambios, tasa de Tráfico y transmisiones. El impuesto de matriculación divide el valor entre 1 + 21 % + tipo, como manda la Orden de precios medios. Las versiones anteriores a 2000 usan el precio pagado, porque no aparecen en el simulador de la Agència Tributària de Catalunya (probado solo con Toyota). Las reglas son las de Cataluña, revisadas el 1/1/2027, y están juntas en `plantilla.html`, en el bloque «Coste puesto en Barcelona». Revísalas cada enero. Los valores de coche nuevo (`NUEVO`) y los transportes son estimaciones.

## Los cinco revisores

Cada coche lleva un análisis plegable: precio y oferta, motor, papeles, coste real y letra pequeña. Son reglas fijas, no una inteligencia artificial, así que no cuestan nada. De los anuncios de eBay se lee el texto completo para buscar condiciones raras. No sustituyen a un mecánico.

Los Golf GTI solo entran si cuestan como mucho el 80 % de lo habitual en su generación, hasta 15.000 € y 220.000 km. Se cambia en `GANGA`, `GANGA_MAX_EUR` y `GANGA_MAX_KM`.

## Cambiar cosas

- Modelos: lista `MODELOS` de `actualizar.py`.
- Precio mínimo (quita piezas sueltas): `PRECIO_MIN`.
- Cada cuánto se actualiza: `cron` en `.github/workflows/actualizar.yml`.

Los coches de `guardados.json` son de otros portales y desaparecen a los 120 días. Algunos llevan en `i` la dirección de la foto del anuncio, servida por el propio portal: si el anuncio se borra, pasa a «Sin foto».

## Reino Unido

- `uk.html` se monta con `plantilla_uk.html` y `guardados_uk.json`. Va en libras y millas, sin comparar con Europa.
- Entran solos los coches de eBay UK (con las mismas claves de eBay) y los de las alertas por correo de Gumtree, AutoTrader, PistonHeads y Car & Classic.
- Facebook Marketplace exige iniciar sesión y no se lee de forma automática. Los coches de ahí se añaden con el formulario.

## Añadir un coche o una foto a mano

En la web, toca «Añadir». Se abre un formulario de GitHub (pestaña Issues). Pega el enlace y adjunta la foto.
Si el coche ya está en la web, solo se le pone la foto. Para quitarlo, cierra el aviso.
Solo cuentan los del dueño del repositorio y sus colaboradores (Settings > Collaborators). Los avisos son públicos.

## Búsqueda de coches nuevos

`busquedas.json` tiene las búsquedas, en cuatro grupos. Una tarea programada lee cada seis horas las páginas de un grupo y apunta los anuncios en un texto; `anadir.py` los filtra, añade los nuevos, baja precios y retira los que faltan dos veces seguidas. Facebook se queda fuera: no admite visitas automáticas.

## Búsqueda automática
`buscar.py` lo lanza GitHub cada 30 minutos: lee por turnos las búsquedas de `busquedas.json` en AutoScout24 y PistonHeads, añade lo nuevo, actualiza precios y retira lo que falta dos veces seguidas. Respeta robots.txt, va despacio y para si un portal lo rechaza. El resumen queda en `busqueda.json`. Facebook no se lee solo.

## Modelos corrientes (Audi, BMW, Mercedes, Range Rover…)

Están en `busquedas.json`, los que llevan `ficha`: valor de nuevo, tipo de matriculación, circulación y motor. Son cifras orientativas puestas a mano. Su precio de venta en España no: `buscar.py` lee cada 4 días los anuncios españoles de AutoScout24, los guarda en `mercado.json` y cada coche se compara con los de año, kilómetros y potencia parecidos (`mercado.py`; hacen falta 5). Se usa el tramo del 25 % al 50 % más barato, menos el 10 % de regateo.

## Tirar un coche para siempre

Se apunta en `descartados.json` con el código del anuncio y el motivo. No vuelve a salir aunque siga a la venta.

## Arancel según dónde se fabricó

Tabla `ORIG` en `plantilla.html`. Desde Reino Unido solo se libra lo fabricado allí y con prueba de origen; lo hecho en la UE (BMW, Audi, Seat…), Japón o EE. UU. paga el 10 %. Fuentes: respuesta del Ministerio de Finanzas irlandés (29/9/2022) y aduanas de Malta. Comprado dentro de la UE, nunca hay arancel.

## Publicar y mantener

`publicar.yml` publica en minutos lo que se sube a `main`. `actualizar.yml` busca coches cada 30 minutos, y en cada pasada consulta la base de datos del Garage para que Supabase no la pause por falta de uso.

Con más de 30 años y original se cuenta como pieza de colección (partida 9705): sin arancel e IVA del 10 %. Si consta algún cambio o cumple los 30 este año, se queda la horquilla.

## Volante sin confirmar

Si el anuncio no dice el lado, el modelo suele venir de Reino Unido o Japón (`RHDM`) y sale un 18 % más barato que sus iguales o promete un 25 % o más, la ficha pide confirmar el volante y calcula cuánto quedaría si va a la derecha. Cuando se confirma que va a la izquierda, se pone `"v": 1` en `guardados.json`; si va a la derecha, a `descartados.json`.

## Marca y aplicación instalable

Los logos originales están en `marca/`. `python marca/hacer.py` los calca y saca el logo de la cabecera (`iconos/logo.svg`) y los iconos de `raiz/`, que se copian tal cual a la raíz de la web junto con `manifest.webmanifest`. Las rutas son relativas porque la web cuelga de `/heat-hills-finds/`. No hay service worker a propósito: no hace falta para instalar y así nunca se sirve una versión vieja.

## Gangas

`gangas.py` busca coches corrientes de cualquier marca en AutoScout24 y guarda en `gangas.json` los que dejarían 1.500 € limpios o más. Lo lanza `gangas.yml` cada media hora, en pasadas cortas que siguen donde quedó la anterior. La página `gangas.html` sale de `plantilla.html`, así que los cambios de diseño valen para las dos. Las averías solo se conocen si salen en el título, y el arreglo es una estimación (lista `AVERIA`).

## Motos de Reino Unido

`motos.py` lee Gumtree (cuatro búsquedas por pasada, porque corta si se le pregunta más) y compara con AutoScout24 España; Motos.net no quiere robots y no se lee; si hay menos de 3 parecidas aquí, con Italia, Francia y Alemania, y la ficha lo avisa. Los modelos están en `LISTA`. Va en la misma pasada que las gangas y sale en `motos.html`, dentro de la pestaña UK.

## Horario

`reloj.yml` y `reloj.sh` lanzan coches y gangas cada media hora de 8:00 a 2:00, hora de Madrid, y nada de 2:00 a 8:00. GitHub se salta muchas ejecuciones programadas, así que cada búsqueda, al acabar, lanza la siguiente. Las motos van cada 6 horas. Para cambiar el horario, edita los dos archivos.
