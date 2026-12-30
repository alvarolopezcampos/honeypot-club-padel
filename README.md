# Honeypot del Club de Pádel Los Olmos

Laboratorio de ciberseguridad tipo CTF para principiantes. Atacas por SSH el servidor de un club de
pádel ficticio y, si quieres, cambias de bando y sigues tu propio rastro como analista.

El servidor es en realidad un **honeypot** hecho con [Cowrie](https://github.com/cowrie/cowrie): un
sistema señuelo que simula ser real y registra todo lo que haces.

> **Aviso:** el entorno es inseguro a propósito. Úsalo solo en tu máquina y no lo expongas a Internet.
> Las personas, contraseñas, DNI e IBAN son inventados. Usa estas técnicas únicamente en
> sistemas propios o con autorización.

## Requisitos

- Docker con Docker Compose
- Conexión a Internet la primera vez, para descargar las imágenes

## Puesta en marcha

```bash
git clone https://github.com/alvarolopezcampos/honeypot-club-padel.git
cd honeypot-club-padel
docker compose up -d --build
docker compose ps
```

| Contenedor | IP | Papel |
|---|---|---|
| `olmos-srv01` | `172.28.10.11` | El objetivo |
| `intruso` | `172.28.10.77` | Tu equipo de ataque |
| `analista` | `172.28.10.50` | Equipo de defensa, con acceso a los registros |

Los tres están en una red interna de Docker, sin salida a Internet ni puertos publicados.

## Historia

El Club de Pádel Los Olmos cambió de servidor en octubre, pero el antiguo, `olmos-srv01`, sigue
encendido. Averigua qué se dejaron olvidado en él.

## Retos de ataque

Entra en tu equipo:

```bash
docker compose exec intruso bash
```

Tienes `nmap`, `hydra` y `ssh`, además de las listas `users.txt` y `wordlist.txt`.

1. **Reconocimiento.** ¿Qué servicio ofrece `172.28.10.11` y en qué versión?
2. **Entrada.** Consigue un usuario y una contraseña válidos.
3. **Exploración.** ¿Quién trabaja en el club? ¿Qué cuenta debería estar dada de baja?
4. **Escalada.** Encuentra las credenciales de una cuenta de servicio y entra con ella.
5. **Objetivo.** Localiza la ficha de socios. ¿Cuántos recibos tiene la remesa de diciembre?

<details>
<summary>Pista para el reto 2</summary>

Hydra puede probar combinaciones de las dos listas contra SSH.
</details>

<details>
<summary>Pista para el reto 3</summary>

Mira las carpetas personales y lo que comparten los empleados en `/srv`.
</details>

<details>
<summary>Pista para el reto 4</summary>

Las tareas automáticas necesitan contraseñas, y a veces alguien las deja escritas en un script.
</details>

## Retos de defensa

Antes de atacar, deja la alarma abierta en otra terminal:

```bash
docker compose exec analista alarma
```

1. ¿Qué acciones hacen saltar cada nivel de alerta?
2. ¿Desde qué IP viene el ataque y qué cuentas ha usado?
3. Reconstruye los comandos del intruso a partir de `/cowrie-var/log/cowrie/cowrie.json`.
4. ¿Qué detalles delatan que el servidor es un honeypot?

Las alertas se guardan en `evidencias/alertas.log`.

## Solución

El recorrido completo, las credenciales y el diseño de las trampas están en
[SOLUCION.md](SOLUCION.md). **Contiene spoilers**, igual que `docker-compose.yml` y las carpetas
`cowrie/` y `tools/`.

## Limpieza

```bash
docker compose down -v                  # borra los registros y empieza de cero
docker compose down -v --rmi local      # borra también las imágenes creadas aquí
```
