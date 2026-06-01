from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Union

from app.ingestion.interfaces import IngestedComment, IngestedPost


MERLO_REGION = {
    "name": "Merlo",
    "province": "Buenos Aires",
    "country": "Argentina",
    "timezone": "America/Argentina/Buenos_Aires",
}


MERLO_LOCALITIES: list[dict[str, Union[list[str], str]]] = [
    {"name": "Merlo Centro", "aliases": ["centro de merlo", "merlo centro", "estacion merlo"]},
    {"name": "San Antonio de Padua", "aliases": ["padua", "estacion padua", "san antonio"]},
    {"name": "Libertad", "aliases": ["libertad merlo"]},
    {"name": "Parque San Martin", "aliases": ["parque san martin", "psm"]},
    {"name": "Mariano Acosta", "aliases": ["mariano acosta"]},
    {"name": "Pontevedra", "aliases": ["pontevedra"]},
    {"name": "Barrio Rivadavia", "aliases": ["rivadavia"]},
    {"name": "Matera", "aliases": ["barrio matera"]},
    {"name": "Agustin Ferrari", "aliases": ["agustin ferrari", "ferrari"]},
    {"name": "Reconquista", "aliases": ["barrio reconquista"]},
    {"name": "Pompeya", "aliases": ["barrio pompeya"]},
    {"name": "Lago del Bosque", "aliases": ["lago del bosque"]},
    {"name": "Merlo", "aliases": ["merlo bs as", "merlo buenos aires"]},
]


MERLO_SOURCES = [
    {
        "platform": "facebook",
        "account_name": "Noticias Merlo Bs As",
        "account_url": "https://www.facebook.com/NoticiasMerloBsAs/?locale=es_LA",
        "source_type": "local_news_page",
        "access_method": "mock_authorized_adapter_pending",
    },
    {
        "platform": "facebook",
        "account_name": "Merlo Real Sin Censuras",
        "account_url": "https://www.facebook.com/MerloRealSinCensuras/?locale=es_LA",
        "source_type": "local_news_page",
        "access_method": "mock_authorized_adapter_pending",
    },
    {
        "platform": "facebook",
        "account_name": "Merlo Gob",
        "account_url": "https://www.facebook.com/MerloGob/?locale=es_LA",
        "source_type": "government_page",
        "access_method": "mock_authorized_adapter_pending",
    },
    {
        "platform": "facebook",
        "account_name": "Merlo Buenos Aires Arg",
        "account_url": "https://www.facebook.com/MerloBuenosAiresArg/?locale=es_LA",
        "source_type": "local_community_page",
        "access_method": "mock_authorized_adapter_pending",
    },
    {
        "platform": "facebook",
        "account_name": "Merlo Noticias Gob",
        "account_url": "https://www.facebook.com/MerloNoticias.gob/",
        "source_type": "local_news_page",
        "access_method": "mock_authorized_adapter_pending",
    },
    {
        "platform": "facebook",
        "account_name": "Noti Merlo Ok",
        "account_url": "https://www.facebook.com/NotiMerloOk/",
        "source_type": "local_news_page",
        "access_method": "mock_authorized_adapter_pending",
    },
]


MAIN_TOPICS = [
    "Seguridad",
    "Inflacion / precios",
    "Educacion",
    "Obra publica",
    "Transporte",
    "Salud",
    "Servicios publicos",
    "Basura / recoleccion",
    "Transito",
    "Politica municipal",
    "Empleo",
    "Vivienda",
    "Comercio",
    "Ambiente",
    "Cortes de luz",
    "Agua / cloacas",
    "Eventos / cultura",
    "Otros",
]


SUBTOPICS = {
    "Seguridad": [
        "Robos en via publica",
        "Entraderas",
        "Falta de patrullaje",
        "Camaras de seguridad",
        "Iluminacion",
        "Inseguridad en paradas de colectivo",
        "Inseguridad escolar",
        "Reclamos a autoridades",
        "Zonas liberadas",
        "Venta de drogas",
        "Violencia",
    ],
    "Inflacion / precios": [
        "Precio de alimentos",
        "Alquileres",
        "Tarifas",
        "Transporte",
        "Combustible",
        "Comercios locales",
        "Sueldos insuficientes",
        "Criticas al gobierno nacional",
        "Criticas al municipio",
        "Criticas a comerciantes",
    ],
    "Obra publica": [
        "Calles",
        "Baches",
        "Asfalto",
        "Veredas",
        "Plazas",
        "Luminarias",
        "Obras inconclusas",
        "Obras valoradas positivamente",
        "Sospecha de propaganda",
        "Reclamo por prioridades",
    ],
    "Transporte": [
        "Colectivos",
        "Tren Sarmiento",
        "Frecuencias",
        "Paradas",
        "Aumentos",
        "Seguridad en transporte",
        "Accesibilidad",
        "Reclamos a empresas",
    ],
    "Salud": [
        "Hospitales",
        "Salitas",
        "Turnos",
        "Ambulancias",
        "Medicamentos",
        "Atencion medica",
        "Dengue",
        "Salud mental",
    ],
    "Educacion": [
        "Escuelas",
        "Infraestructura escolar",
        "Docentes",
        "Paros",
        "Comedores",
        "Seguridad escolar",
        "Vacantes",
    ],
}


POST_SCENARIOS = [
    ("Seguridad", "San Antonio de Padua", "Robo cerca de la estacion de Padua durante la noche."),
    ("Seguridad", "Merlo Centro", "Vecinos denuncian arrebatos en Merlo Centro y piden patrullaje."),
    ("Seguridad", "Libertad", "Nuevo reclamo por falta de iluminacion en Libertad."),
    ("Seguridad", "Parque San Martin", "Preocupacion por robos en paradas de colectivo de Parque San Martin."),
    ("Seguridad", "Pontevedra", "Comerciantes de Pontevedra piden mas camaras de seguridad."),
    ("Inflacion / precios", "Merlo Centro", "Relevamiento de precios en comercios de Merlo Centro."),
    ("Inflacion / precios", "Padua", "Aumento del boleto y quejas por el costo del transporte en Padua."),
    ("Inflacion / precios", "Libertad", "Vecinos de Libertad hablan de alquileres y sueldos que no alcanzan."),
    ("Obra publica", "Mariano Acosta", "Avanza una obra de asfalto en Mariano Acosta."),
    ("Obra publica", "Merlo Centro", "Reclamos por baches y veredas rotas cerca del centro de Merlo."),
    ("Obra publica", "Parque San Martin", "Colocan nuevas luminarias en Parque San Martin."),
    ("Transporte", "San Antonio de Padua", "Usuarios reclaman mas frecuencia de colectivos hacia Padua."),
    ("Transporte", "Merlo Centro", "Demoras en el Tren Sarmiento generan quejas en Merlo."),
    ("Transporte", "Pontevedra", "Vecinos de Pontevedra piden mejores paradas y accesibilidad."),
    ("Salud", "Merlo", "Largas esperas para turnos en hospitales y salitas de Merlo."),
    ("Salud", "Libertad", "Campana de prevencion de dengue en Libertad."),
    ("Salud", "Mariano Acosta", "Reclamos por ambulancias y guardias en Mariano Acosta."),
    ("Educacion", "Padua", "Familias piden arreglos en una escuela de Padua."),
    ("Educacion", "Merlo Centro", "Debate por vacantes escolares en Merlo Centro."),
    ("Educacion", "Parque San Martin", "Reclamo por seguridad escolar en Parque San Martin."),
    ("Cortes de luz", "Libertad", "Corte de luz afecta varias cuadras de Libertad."),
    ("Agua / cloacas", "Pontevedra", "Vecinos denuncian problemas de cloacas en Pontevedra."),
    ("Basura / recoleccion", "Merlo Centro", "Quejas por recoleccion de basura en Merlo Centro."),
    ("Politica municipal", "Merlo", "Debate por prioridades del municipio en obras y servicios."),
    ("Empleo", "Merlo", "Comercios locales hablan de empleo y changas."),
    ("Vivienda", "Parque San Martin", "Preocupacion por alquileres y acceso a vivienda."),
    ("Comercio", "Padua", "Comerciantes de Padua reportan baja de ventas."),
    ("Ambiente", "Mariano Acosta", "Reclamos por basural y humo en Mariano Acosta."),
    ("Eventos / cultura", "Merlo Centro", "Festival cultural en la plaza central de Merlo."),
    ("Transito", "Merlo Centro", "Quejas por semaforos y embotellamiento en Merlo Centro."),
]


COMMENT_TEMPLATES = {
    "Seguridad": [
        "Vivo en {locality} y da miedo volver de noche, hace falta mas patrullaje.",
        "En mi barrio ya robaron dos veces, pongan camaras y luz.",
        "No puede ser tanta inseguridad, la parada del colectivo es tierra de nadie.",
        "Gracias por visibilizarlo, ojala manden patrulleros.",
        "Esto pasa siempre cerca de {locality}, es un desastre.",
    ],
    "Inflacion / precios": [
        "En {locality} los precios del super estan imposibles, el sueldo no alcanza.",
        "El boleto aumento y cada viaje duele, mas para los que trabajan lejos.",
        "Soy comerciante y tambien suben los proveedores, no es tan simple.",
        "Alquileres por las nubes, imposible vivir tranquilo.",
        "Todo caro y encima los servicios llegan con aumento.",
    ],
    "Obra publica": [
        "La calle de {locality} tiene baches hace meses, arreglen eso primero.",
        "Bien por el asfalto, pero faltan veredas y luminarias.",
        "Parece propaganda, la obra queda inconclusa y nadie responde.",
        "En mi cuadra cuando llueve no se puede pasar.",
        "Valoro que arreglen la plaza, ojala la mantengan.",
    ],
    "Transporte": [
        "El colectivo tarda una hora en {locality}, necesitamos mas frecuencia.",
        "El Tren Sarmiento viene con demoras todos los dias.",
        "La parada esta oscura y es insegura a la noche.",
        "El aumento del boleto pega fuerte.",
        "Hagan refugios y rampas, hay gente mayor esperando parada.",
    ],
    "Salud": [
        "En la salita de {locality} no hay turnos, urgente mejorar la atencion.",
        "La guardia del hospital esta saturada y la gente espera horas.",
        "Por dengue deberian fumigar mas seguido.",
        "Mi mama necesita medicamentos y no consigue.",
        "Faltan ambulancias, cuando llamas tardan demasiado.",
    ],
    "Educacion": [
        "La escuela de {locality} necesita arreglos, los chicos no pueden estudiar asi.",
        "Faltan vacantes y nadie da respuesta clara.",
        "Los docentes hacen lo que pueden, el edificio esta abandonado.",
        "El comedor escolar deberia funcionar mejor.",
        "La salida de la escuela esta insegura, falta patrullaje.",
    ],
    "default": [
        "En {locality} tambien pasa, hace falta una respuesta concreta.",
        "Esto se tiene que resolver con datos y prioridades.",
        "No todos opinamos igual pero el reclamo es real.",
        "Ojala mejore pronto.",
        "Hay mucha bronca porque nadie explica nada.",
    ],
}


SPAM_COMMENTS = [
    "SORTEO gana un celular, manda WhatsApp al 11 2345 6789",
    "Prestamo rapido sin requisitos click en www.promo-falsa.example",
    "Seguidores reales para tu pagina, promocion unica",
    "Oferta imperdible contactanos a ventas@example.com",
]

OTHER_LOCATION_COMMENTS = [
    "Soy de Salta y pasa igual, no es solo Merlo.",
    "Aca en Cordoba tambien subio todo, es tema nacional.",
    "En CABA pasa igual con el transporte.",
]

PII_COMMENTS = [
    "Tengo fotos del problema, escriban a vecino{idx}@example.com asi paso datos.",
    "La direccion exacta es calle Falsa {idx}, revisen esa cuadra.",
    "Mi DNI: 30111222 figura en el reclamo y nadie responde.",
    "Llamen al 11 2345 {idx:04d}, tengo testigos.",
]


def get_locality_aliases() -> dict[str, list[str]]:
    return {item["name"]: list(item["aliases"]) for item in MERLO_LOCALITIES}


def generate_mock_merlo_posts() -> list[IngestedPost]:
    base = datetime(2026, 5, 26, 12, 0, tzinfo=timezone.utc)
    posts: list[IngestedPost] = []
    comment_index = 0

    for index, (topic, locality, text) in enumerate(POST_SCENARIOS, start=1):
        source = MERLO_SOURCES[(index - 1) % len(MERLO_SOURCES)]
        published_at = base - timedelta(days=(index - 1) % 7, hours=index % 5)
        comments_for_post = 17 if index <= 20 else 16
        comments: list[IngestedComment] = []
        templates = COMMENT_TEMPLATES.get(topic, COMMENT_TEMPLATES["default"])

        for offset in range(comments_for_post):
            comment_index += 1
            if comment_index % 37 == 0:
                comment_text = SPAM_COMMENTS[comment_index % len(SPAM_COMMENTS)]
            elif comment_index % 23 == 0:
                comment_text = OTHER_LOCATION_COMMENTS[comment_index % len(OTHER_LOCATION_COMMENTS)]
            elif comment_index % 41 == 0:
                comment_text = PII_COMMENTS[comment_index % len(PII_COMMENTS)].format(idx=comment_index)
            else:
                template = templates[(offset + index) % len(templates)]
                comment_text = template.format(locality=locality)

            comments.append(
                IngestedComment(
                    external_id=f"mock-comment-{comment_index}",
                    external_author_id=f"mock-author-{(comment_index % 170) + 1}",
                    published_at=published_at + timedelta(minutes=offset * 7),
                    text=comment_text,
                )
            )

        posts.append(
            IngestedPost(
                external_id=f"mock-post-{index}",
                source_account_url=source["account_url"],
                published_at=published_at,
                text=text,
                post_url=f"{source['account_url'].split('?')[0].rstrip('/')}/posts/mock-{index}",
                reactions_count=40 + index * 7,
                comments_count=len(comments),
                shares_count=5 + index % 9,
                media_type="photo" if index % 3 == 0 else "text",
                comments=comments,
                metadata={"topic_hint": topic, "locality_hint": locality},
            )
        )

    return posts
