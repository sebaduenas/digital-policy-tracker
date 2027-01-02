"""Filtro por materia y rango.

Entra el título oficial (más el organismo) y sale una de cuatro decisiones:

  candidato   trata una materia del sitio y tiene rango suficiente
  cambio      menciona una norma que ya tiene ficha (alerta, nunca se descarta)
  revisar     ley o decreto legislativo cuyo título no revela la materia
  descartado  el resto, con el motivo

El filtro prefiere equivocarse por exceso: lo que deja pasar lo lee después
una persona, lo que descarta no lo ve nadie. El vocabulario está en español,
portugués y francés, sin tildes, porque se compara contra texto normalizado.
"""
from __future__ import annotations

import re
import unicodedata


def normalizar(s: str) -> str:
    nfd = unicodedata.normalize("NFD", (s or "").lower())
    return " ".join("".join(c for c in nfd if not unicodedata.combining(c)).split())


def _exp(*partes: str) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(partes) + ")")


DIG = r"(?:digita(?:l|les|is|ux)|electronic[oa]s?|eletronic[oa]s?|numerique|en linea|online|en internet|na internet|virtual(?:es)?|virtuais|tecnologic[oa]s?|informatic[oa]s?|ciber\w*)"

AREAS: dict[str, re.Pattern] = {
    "ia": _exp(
        r"inteligencias? artificia(?:l|les|is)", r"intelligence artificielle",
        r"algoritm\w*", r"deep ?fakes?", r"ultrafals\w*", r"aprendizaje automatico",
        r"sistemas? autonomos? de decision", r"decision(?:es)? automatizad\w*",
        r"reconocimiento facial", r"reconhecimento facial", r"neuro(?:derechos?|tecnologi\w*|datos|direitos)",
        r"robotica", r"contenidos? sinteticos?", r"tecnologias (?:criticas|emergentes|disruptivas)",
        r"vehiculos? autonomos?"),
    "pdp": _exp(
        r"datos? (?:de caracter )?personal(?:es)?", r"dados pessoais", r"donnees (?:a caractere )?personnel\w*",
        r"proteccion de (?:los )?datos", r"protecao de dados", r"habeas data", r"privacidade?\b",
        r"datos? (?:sensibles|biometric\w*|geneticos|de salud)", r"dados (?:sensiveis|biometricos)",
        r"biometri\w*", r"informacion crediticia", r"historia(?:l|les)? crediticia", r"buros? de credito",
        r"tratamiento (?:masivo )?de datos", r"bases? de datos", r"bancos? de dados", r"banco de datos",
        r"delegados? de proteccion", r"videovigilancia", r"derecho al olvido", r"suplantacion de identidad"),
    "ciberseguridad": _exp(
        r"ciber\w*", r"cyber\w*", r"seguridad (?:de la informacion|informatica|digital|cibernetica)",
        r"seguranca (?:da informacao|cibernetica|digital)", r"delitos? (?:informaticos?|electronicos?|digitales)",
        r"crimes? (?:ciberneticos?|digitais|informaticos?)", r"datos informaticos", r"infraestructuras? criticas?",
        r"infraestruturas? criticas?", r"incidentes? (?:ciberneticos?|informaticos?|de seguridad)",
        r"fraudes? (?:electronic\w*|eletronic\w*|informatic\w*|digita\w*|bancari\w*|cibernetic\w*)",
        r"estafas? (?:electronic\w*|informatic\w*|digita\w*|virtual\w*|bancari\w*)", r"provas? digita\w*|evidencia digital|investigac\w+ digita\w*", r"golpes? digita\w*",
        r"phishing|smishing|vishing", r"operadores? de importancia vital", r"\bcsirts?\b|\bcerts?\b",
        r"continuidad (?:operativa|operacional|tecnologica)", r"riesgos? tecnologicos?",
        r"extors\w+ .{0,60}(?:telefon\w*|" + DIG + ")"),
    "propiedad-intelectual": _exp(
        r"derechos? de autor(?:es)?", r"direitos? autora(?:l|is)", r"droits? d.auteur",
        r"propiedad (?:intelectual|industrial)", r"propriedade (?:intelectual|industrial)", r"propriete intellectuelle",
        r"patentes?\b(?! de (?:comercio|invalidez|circulacion|sanidad|navegacion|alcohol))",
        r"cooperacion en materia de patentes", r"em materia de patentes", r"coproducao (?:cinematogra|audiovisua)\w*", r"marcas? (?:comercia\w*|de fabrica|registradas?)",
        r"derechos? conexos", r"gestion colectiva", r"obtenciones vegetales", r"programas? de computador\w*",
        r"software", r"\bcine\b", r"cinematogra\w*|audiovisua\w*", r"secretos? (?:industrial\w*|empresarial\w*|comercial\w*)"),
    "plataformas": _exp(
        r"plataformas? (?:" + DIG + r"|de (?:servicios|reparto|entrega|transporte|intermediacion|streaming|video|comercio|apuestas|juego))",
        r"plataformas? .{0,40}" + DIG, r"redes sociales", r"redes sociais", r"reseaux sociaux",
        r"comercio (?:electronico|digital)", r"comercio eletronico", r"e-?commerce",
        r"servicios? digita\w*", r"servicos? digita\w*", r"mercados? digita\w*", r"economia digital",
        r"intermediarios? (?:de internet|digita\w*)", r"proveedores? de (?:servicios de )?internet",
        r"provedores? de (?:aplicac\w*|internet|conexao)", r"marco civil da internet", r"\binternet\b",
        r"desinformaci?on", r"desinformacao", r"noticias falsas", r"contenidos? (?:digita\w*|en linea|ilicit\w*)",
        r"conteudos? (?:digita\w*|ilicit\w*)", r"medios (?:digitales|electronicos|telematicos)", r"entornos? (?:digitales|virtuales|en linea)", r"trabajador\w* digita\w*|repartidor\w*", r"violencia (?:digital|telematica|cibernetica)", r"ciberacoso|ciberviolencia",
        r"apuestas? (?:deportivas? )?(?:en linea|online|electronic\w*|remot\w*|digita\w*|virtual\w*)", r"apuestas deportivas",
        r"apostas? (?:de quota fixa|online|eletronic\w*|virtua\w*)", r"juegos? (?:de azar )?(?:en linea|online|remotos|virtuales|de suerte y azar .{0,30}internet)",
        r"video ?juegos?", r"trabaj\w+ .{0,50}plataformas?", r"publicidad (?:digital|en internet|en linea)", r"influencers?|influenciador\w*",
        r"patrones oscuros", r"multimidia", r"streaming", r"teletrabajo", r"discurso de odio", r"imagenes? intimas?|contenido intimo"),
    "fintech": _exp(
        r"fintec\w*", r"tecnologia financiera", r"activos? (?:virtual\w*|digita\w*)", r"ativos? virtua\w*",
        r"cripto\w*", r"moneda digital", r"moeda digital", r"tokeniz\w*", r"\btokens?\b", r"cadena de bloques|blockchain", r"registro distribuid\w*|\bdlt\b",
        r"(?:finanzas|banca|sistema de finanzas) abiertas?", r"open (?:finance|banking|insurance)",
        r"pagos? (?:digita\w*|electronic\w*|instantane\w*|inmediat\w*|movil\w*|en tiempo real|interoperable\w*)",
        r"pagamentos? (?:instantane\w*|digita\w*|eletronic\w*)", r"arranjos? de pagamento", r"instituic\w+ de pagamento",
        r"\bpix\b", r"\bspei\b", r"\bcodi\b|\bdimo\b", r"sistemas? (?:nacional )?de pagos?", r"servicios? de pagos?\b(?! (?:inmediat|digital|electron))", r"servicos? de pagamento",
        r"proveedores? de servicios de pago", r"tarjetas? de pago", r"dinero electronico", r"moeda eletronica",
        r"billeteras?", r"carteras? digita\w*", r"transferencias? (?:electronic\w*|inmediat\w*|interbancari\w*|movil\w*|de fondos)",
        r"financiamiento (?:colectivo|participativo)", r"crowdfunding", r"prestamistas? digita\w*|creditos? digita\w*",
        r"corresponsales? digita\w*", r"banking as a service|\bbaas\b", r"aceptacion de pagos", r"medios de disposicion", r"inclusion financiera", r"autocustodi\w*", r"sandbox|arenero|espacio controlado de prueba|ambiente controlado", r"cuentas? mula", r"mercados? de prediccion",
        r"\bqr\b", r"bancos? digita\w*", r"computacion en la nube"),
    "telecom": _exp(
        r"telecom\w*", r"espectro (?:radio\w*|electromagn\w*)?", r"radio ?electric\w*", r"radioeletric\w*", r"radiofrecuencia\w*|radiofrequencia\w*",
        r"bandas? de (?:frecuencia\w*|\d+)", r"faixas? de (?:radio)?frequencia", r"frecuencias?\b", r"atribucion de frecuencias",
        r"banda ancha", r"banda larga", r"\b[56] ?g\b", r"\bimt\b", r"fibra optica", r"cables? submarinos?", r"cabos? submarinos?",
        r"satel\w*", r"sistema de satelites", r"\bcelulares\b", r"comunicacoes ilicitas", r"neutralidad\w* (?:de|da) (?:la )?rede?", r"interconexion", r"telefoni\w*", r"telefon\w*", r"lineas? moviles?",
        r"servicios? moviles?", r"itinerancia|roaming", r"portabilidad\w* numerica", r"numeracion", r"television (?:digital|terrestre|abierta)", r"radiodifusi?on|radiodifusao",
        r"servicio universal", r"conectividad\w*", r"centros? de datos", r"data ?centers?", r"\btic\b", r"tecnologias? de (?:la )?informacion", r"tecnologias? da informacao",
        r"infraestructura (?:digital|de telecom\w*|pasiva)", r"\bantenas?\b", r"comunicaciones electronicas", r"redes (?:fijas|moviles|comunitarias)", r"imei\b|dispositivos? moviles?"),
    "soberania": _exp(
        r"soberania (?:digital|tecnologica|de (?:los )?datos|de dados)", r"localizacion de datos", r"localizacao de dados",
        r"transferencias? (?:nacionales? e )?internaciona\w* de (?:datos|dados)", r"clausulas contractuales",
        r"flujos? (?:transfronterizos?|internacionales?) de datos", r"nube (?:publica|soberana|del estado|gubernamental)", r"(?:en la|computacion en) nube|computacao em nuvem|\bcloud\b",
        r"cables? submarinos?", r"centros? de datos", r"semicondu[ct]\w*", r"nivel adecuado de proteccion|adequacao .{0,40}dados"),
    "identidad-digital": _exp(
        r"identidade? (?:digita\w*|electronic\w*)", r"identificacion (?:digital|electronica|biometrica)", r"cedula .{0,30}digital", r"documento .{0,30}identida\w* .{0,30}(?:digital|electronic\w*)",
        r"firmas? (?:electronic\w*|digita\w*)", r"assinaturas? (?:eletronic\w*|digita\w*)", r"signature electronique",
        r"certifica(?:dos?|cion|cao) digita\w*", r"certificados? electronicos?", r"\bicp-brasil\b", r"servicios de confianza", r"sellos? de tiempo",
        r"gobierno (?:digital|electronico|abierto)", r"\w+\.gov\.br\b", r"governo (?:digital|eletronico)", r"transformaci?on digital", r"transformacao digital",
        r"interoperabilidade?", r"interconexion .{0,30}(?:informacion|registros)", r"soluci?on(?:es)? tecnologica", r"tramit\w+ (?:digital\w*|electronic\w*|en linea|administrativ\w*)", r"simplificacion .{0,40}(?:digital|tramites)",
        r"procedimientos? administrativos? electronicos?", r"notificacion(?:es)? electronicas?", r"expedientes? (?:electronicos?|digitales?)", r"folio electronico", r"registro civil",
        r"ventanilla unica", r"clave unica", r"registro nacional de poblacion", r"curp\b", r"plataforma unica de identidad", r"datos abiertos|dados abertos", r"gobernanza de (?:los )?datos|governanca de dados", r"firma manuscrita",
        r"documentos? electronicos?|documentos? eletronicos?", r"voto electronico"),
    "menores-online": _exp(
        r"(?:nin[oa]s?|menores|adolescentes|criancas?|infancia|enfants|mineurs).{0,90}" + DIG,
        DIG + r".{0,90}(?:nin[oa]s?|menores|adolescentes|criancas?|infancia|enfants|mineurs)",
        r"(?:nin[oa]s?|menores|adolescentes|criancas?).{0,60}(?:redes socia\w*|internet|pantallas|celulares|videojuegos)",
        r"(?:redes socia\w*|internet|pantallas|celulares|telefonos moviles).{0,60}(?:nin[oa]s?|menores|adolescentes|criancas?|escol\w*|estudiantes)",
        r"verificacion de (?:la )?edad", r"verificacao de idade", r"eca digital", r"grooming|sexting", r"material de abuso sexual", r"pornografia infanti\w*"),
}

# Términos que por sí solos traen mucho ruido: solo cuentan si además hay un
# término digital en el título o el organismo es un regulador de la materia.
DEBILES = _exp(
    r"frecuencias?\b", r"numeracion", r"interconexion", r"telefon\w*", r"software", r"registro civil", r"espectro\b(?! radio)",
    r"bases? de datos", r"banco de datos", r"ventanilla unica", r"conectividad\w*", r"audiovisua\w*", r"cinematogra\w*", r"biometri\w*",
    r"servicios? de pagos?\b", r"medios electronicos", r"transferencias? de fondos", r"patentes?\b", r"marcas? \w+", r"continuidad (?:operativa|operacional)", r"robotica",
    r"tramit\w+ administrativ\w*", r"servicio universal", r"incidentes? de seguridad", r"obtenciones vegetales", r"frecuencia\b", r"satel\w*", r"clausulas contractuales",
    r"infraestructuras? criticas?", r"antenas?\b", r"servicios? moviles?", r"servicios? digita\w*", r"tecnologias? de (?:la )?informacion",
    r"tarjetas? de pago", r"apuestas deportivas", r"privacidade?\b", r"simplificacion")
DIGITAL = re.compile(DIG + r"|\binternet\b|telecomunica|tecnologia|algoritm|\bdatos\b|\bdados\b|radioelectric|espectro")

# Reguladores cuya sola firma ubica la materia. Clave: expresión que se busca
# en el organismo y en el título; valor: área por omisión.
REGULADORES: list[tuple[re.Pattern, str]] = [(re.compile(e), a) for e, a in [
    (r"\banpd\b|\baaip\b|agencia de acceso a la informacion|\burcdp\b|\bspdp\b|proteccion de datos personales|agencia de proteccion de datos|\bprodhab\b|\bantai\b|protecao de dados", "pdp"),
    (r"\banatel\b|\benacom\b|\bsubtel\b|subsecretaria de telecomunicaciones|\bcrc\b|comision de regulacion de comunicaciones|\bsutel\b|\barcotel\b|\bindotel\b|\bconatel\b|\bosiptel\b|\bursec\b|\bosinergmin-tel\b|\batt\b|\btelcor\b|\bsiget\b|superintendencia de telecomunicaciones|comision reguladora de telecomunicaciones|agencia de transformacion digital|\bmicitt\b|\bmincom\b|agencia nacional del espectro|tecnologias de la informacion y las? comunicacion|(?<!transportes y )telecomunicaciones", "telecom"),
    (r"\banci\b|agencia nacional de ciberseguridad|centro nacional de ciberseguridad", "ciberseguridad"),
    (r"\bagesic\b|\bagetic\b|\bsegdi\b|gobierno digital|transformacion digital|\bogtic\b|\baig\b|innovacion gubernamental|\biti\b instituto nacional de tecnologia da informacao", "identidad-digital"),
    (r"\binapi\b|\binpi\b|\bimpi\b|\bdinapi\b|\bindautor\b|\bsenadi\b|derecho de autor|propiedad (?:intelectual|industrial)", "propiedad-intelectual"),
]]

# Actos particulares o de gestión interna: no son normas generales.
PARTICULAR = _exp(
    r"nombr(?:an?|ase|amientos?)\b", r"design(?:an?|ase|ar|acion(?:es)?|ese)\b", r"nomeia", r"exonera\b", r"acepta(?:n|se|cion)? .{0,20}renuncia", r"renuncia (?:de|del) ", r"renuncia no voluntaria", r"cesa en", r"ces(?:e|ase) de",
    r"licitaci?on", r"licitacao", r"adjudica\w*", r"convocatoria (?:a|para) (?:la )?(?:licitacion|concurso|beca)", r"concurso (?:publico|de meritos|de antecedentes)", r"concurso n",
    r"viatic\w*", r"comision de servicio", r"autoriza (?:el |la )?(?:viaje|contratacion|gasto|transferencia (?:financiera|de recursos))", r"viaje (?:al|a la|de)", r"pasajes",
    r"inscripcion de la base de datos", r"base de datos de nombre", r"extradicion", r"pension (?:de|por)", r"condecora\w*|medalla", r"arriendo|arrendamiento",
    r"edictos?\b", r"declara (?:desierta|heredero)", r"credito (?:suplementario|extraordinario)", r"ampliacion presupuest\w*", r"presupuesto (?:institucional|analitico)", r"modificacion(?:es)? presupuest\w*",
    r"reasignacion|encarg(?:a|atura) .{0,30}(?:funciones|puesto|despacho)", r"promocion(?:es)? de personal", r"plantas? de personal", r"cuadro para asignacion", r"asciende", r"homologa(?:cion)? de (?:equipo|acta|acuerdo)", r"convenio colectivo",
    r"(?:otorga|renueva|transfiere|cancela|modifica|extingue|caduca)\w* .{0,60}(?:concesion|permiso|licencia|autorizacion)\b.{0,60}(?:a |al |de |favor)",
    r"(?:concesion|permiso|autorizacion) .{0,40}(?:a favor de|otorgad[ao] a)", r"solicitud de (?:concesion|modificacion)", r"calendario de sesiones", r"consejer[oa]s? .{0,30}regional",
    r"tipo de cambio", r"tasas? de interes interbancari\w*", r"costo porcentual promedio", r"cotizacion(?:es)? (?:de|del) ", r"personalidad juridica|personeria juridica", r"ratifica .{0,30}(?:nombramiento|como)",
    r"aviso (?:de inicio|por el que se da a conocer el (?:extracto|domicilio))", r"extracto (?:de la solicitud|del titulo|de concesion)", r"emplazamiento", r"fe de erratas", r"delegacion de firma",
    r"recursos? de (?:reposicion|apelacion|reconsideracion|revision|queja|revocatoria)", r"recupera\w* .{0,30}codigo", r"(?:asigna|niega la asignacion|devolucion)\w* .{0,60}(?:codigos?|numeros?|numeracion|canal(?:es)?|identidad|frecuencias?|indicativo)\b",
    r"archiva una actuacion", r"desistimiento", r"solucion de controversias", r"oferta basica de interconexion", r"mandato de (?:comparticion|interconexion|acceso)", r"barreras? burocraticas?", r"comite de seguridad de la informacion", r"politica de seguridad de la informacion", r"otorgan? a la empresa", r"terminacion de una relacion de acceso", r"investigacion administrativa",
    r"convenio de coordinacion", r"certifica extincion", r"feria\b", r"corrige un error formal", r"clasificador de cargos", r"clasifica la mercancia", r"antidumping|dumping", r"transferencia de concesion",
    r"indicacion geografica|denominacion de origen", r"jubilacion", r"mision (?:oficial|en el exterior)", r"permisos? anual(?:es)?", r"bloqueo electronico temporal", r"g\.i\.t\.", r"ref:\d+", r"suspend\w+ (?:las labores|los plazos)", r"dias .{0,40}inhabiles", r"rechazase", r"calendario del? presupuesto", r"codigo de conducta", r"codigo de etica institucional", r"transferencia financiera",
    r"procedimiento (?:sancionador|ordinario)", r"proyecto emblematico", r"notificase", r"comite de gestion de calidad", r"autoriza(?:n|se)? (?:viaje|a [a-z ]{0,40}s\.?a\b|mision|transferencia)", r"delega(?:n|se)?\b .{0,60}(?:facultad|atribucion|funcion|representante|viceministr)", r"destaque|destacar a",
    r"condiciones de referencia presentadas", r"consejos? de salarios?", r"prorrogase el plazo", r"deniegase", r"ampliacion de oficio de plazos", r"manual de organizacion", r"avoca conocimiento", r"derecho de peticion",
    r"(?:conforma|crea|integra)\w* (?:el|la|un|una) (?:comite|comision|grupo de trabajo) (?:de|para) .{0,40}(?:institucional|proteccion de datos|tecnologias|seguridad)", r"prohibe transitoriamente la comercializacion", r"retirar del comercio",
    r"delegan? (?:en|al?)\b", r"expropiacion", r"perfiles de puestos", r"compra directa", r"incorporacion de diversas autoridades", r"calificacion .{0,30}(?:fabricante|proveedor)", r"dia (?:nacional|internacional|de la|del)\b", r"semana nacional", r"declara (?:de interes (?:nacional|cultural|turistico)|monumento|huesped)", r"denominase|nomina .{0,20}(?:puente|calle|rodovia|trecho)")

# Brasil otorga cada emisora de radio o televisión con un decreto propio, y el
# Congreso la confirma con otro: son cientos al año y ninguno es norma general.
EMISORA = re.compile(r"(?:outorga|renova|autoriza|transfere|perempta)\w*\b.{0,60}(?:concess|permiss|autorizac|outorga).{0,400}radiodifus|ato que (?:outorga|renova|autoriza)")

# Leyes sin contenido regulatorio: homenajes, patrimonio, nombres, festividades,
# préstamos, presupuesto y convenios de rutina.
PROTOCOLAR = _exp(
    r"patrimonio (?:nacional|cultural|inmaterial|historico)", r"(?:rinde|rinden|se rinde) (?:homenaje|honores|tributo)", r"exalta\w*", r"conmemora\w*", r"monumento", r"hijo ilustre",
    r"capital nacional d", r"feriado|asueto", r"denominac\w+", r"institui o dia", r"dia nacional", r"livro dos herois", r"rota turistica", r"confere .{0,30}titulo",
    r"contrato de (?:prestamo|produccion|exploracion|asociacion)", r"convenio de (?:prestamo|financiacion|financiamiento)", r"aprueba .{0,20}(?:emprestito|contrato de)", r"transferencia,? a titulo (?:gratuito|oneroso)",
    r"presupuesto (?:general|de la nacion|del estado|de rentas)", r"creditos? (?:extraordinario|suplementar|especial)", r"abre (?:ao|credito)", r"servicios aereos", r"nacionalidad por gracia", r"doble (?:tributacion|imposicion)",
    r"declara .{0,60}(?:festival|feria|carnaval|fiesta|semana santa)", r"carrera (?:administrativa|publica) ", r"area verde|predio|terreno|inmueble")


# Reformas a compilaciones financieras: el título nunca dice la materia y ahí
# van la biometría bancaria, las tarjetas y los activos virtuales.
RESERVADO = re.compile(r"disposiciones de caracter general (?:aplicables a las (?:instituciones|entidades|redes)|a que se refiere)|reglas de caracter general a que se refiere|codificacion de resoluciones|gestion de conducta de mercado|circular n?.{0,3}3\.978")

LEYES = {"ley", "decreto-legislativo", "medida-provisoria", "dfl", "ley-complementaria", "decreto-ley", "dnu"}
CENTRALES = LEYES | {"decreto", "politica", "reglamento", "acuerdo"}


# Cuando el acto dicta o reforma una ley, un término débil basta: son pocas y
# "Ley de Cine" pesa más que "autoriza rodaje cinematográfico".
DICTA_LEY = re.compile(r"^(?:ley|lei)\b|(?:expide|crea|promulga|sanciona|reform\w+|modifica\w*|adicionan?) .{0,80}\bley\b")


# Nombres de organismos que contienen la materia sin tratarla.
NOMBRE_PROPIO = re.compile(r"(?:defensa de la competencia y (?:de la )?proteccion de la propiedad intelectual|(?:ministerio|secretari\w+ regional(?:es)? ministerial(?:es)?) de transportes y telecomunicaciones)")

# Hay reguladores que publican sobre todo permisos, sanciones y actos internos:
# de ellos solo interesa lo que suena a regla general.
CASUISTICOS = re.compile(r"\b(?:ursec|urcdp)\b")
GENERAL = _exp(r"reglament\w*", r"normas?\b", r"criterios?", r"requisitos", r"instructivo", r"guias?\b", r"clausulas", r"lineamientos", r"obligacion\w*", r"condiciones", r"plan (?:nacional|de)", r"estandar\w*",
               r"dictamen", r"proyecto de", r"consulta publica", r"regimen", r"aprob\w+ (?:el|la|los|las) ", r"nuevo sistema", r"procedimientos? (?:para|de)")


def areas_de(texto: str) -> list[str]:
    n = NOMBRE_PROPIO.sub(" ", normalizar(texto))
    n_sin_debiles = DEBILES.sub(" ", n)
    digital = bool(DIGITAL.search(n_sin_debiles) or DICTA_LEY.search(n))
    halladas = []
    for area, exp in AREAS.items():
        # Un hallazgo que es solo un término débil exige contexto digital; si el
        # hallazgo es más largo ("pagos inmediatos", "ley de cine") vale por sí mismo.
        if any(digital or not DEBILES.fullmatch(m[0]) for m in exp.finditer(n)):
            halladas.append(area)
    return halladas


def regulador(organismo: str, titulo: str = "") -> str | None:
    """Área del regulador que firma. El organismo manda; el título es respaldo
    solo para siglas inequívocas al comienzo."""
    n = normalizar(organismo)
    for exp, area in REGULADORES:
        if exp.search(n):
            return area
    m = re.match(r"(?:RESOLUCI[OÓ]N )?(?:No\. )?(SPDP|ARCOTEL|SENADI|MINTEL)-", titulo)
    if m:
        return {"SPDP": "pdp", "ARCOTEL": "telecom", "SENADI": "propiedad-intelectual", "MINTEL": "identidad-digital"}[m[1]]
    inicio = normalizar(titulo)[:60]
    for exp, area in REGULADORES:
        if re.match(r"(?:resolucion|resolucao|circular)[^a-z]{0,3}\w*[ /]*(?:" + exp.pattern + ")", inicio):
            return area
    return None


def tipo_de(titulo: str, numero: str = "") -> str:
    """Rango de la norma según su encabezado."""
    n = normalizar(f"{numero} {titulo}")[:160]
    orden = [
        ("proyecto", r"\b(?:proyecto de ley|projeto de lei|plp? \d+|pec \d+|boletin \d+|iniciativa)\b"),
        ("medida-provisoria", r"\bmedida provisoria\b|\bmpv\b"),
        ("ley-complementaria", r"\blei complementar\b"),
        ("decreto-legislativo", r"\bdecreto legislativo\b"),
        ("decreto-ley", r"\bdecreto[- ](?:con fuerza de )?ley\b|\bdecreto-lei\b|\bdfl\b"),
        ("dnu", r"\bdecreto de necesidad y urgencia\b|\bdnu\b"),
        ("resolucion", r"\bresoluci?on\b|\bresolucao\b|\bportaria\b|\bdisposici?on\b|\binstrucao normativa\b|\bprovidencia\b"),
        ("circular", r"\bcircular\b|\bcarta circular\b|\bcomunicacion [a-c]\b|\bnorma de caracter general\b"),
        ("ley", r"\bley(?:es)?\b(?! organica municipal)|\blei\b|\bloi\b|\bcodigo\b(?! de (?:conducta|etica))"),
        ("decreto", r"\bdecreto\b|\bdecret\b|\bdecreta\b"),
        ("politica", r"\b(?:politica|estrategia|plan|programa) (?:nacional|publica|sectorial|estrateg\w+)\b"),
        ("reglamento", r"\breglamento\b|\bregulamento\b|\breglement\b"),
        ("acuerdo", r"\bacuerdo\b"),
        ("lineamientos", r"\blineamientos\b|\bdisposiciones de caracter general\b|\bnorma\b|\bdirectiva\b|\bmanual\b"),
    ]
    # Gana lo que aparece antes en el título: "Decreto que modifica la Ley X"
    # es un decreto. Con empate gana el orden de la lista, de más específico a menos.
    mejor, pos = "otro", 10**6
    for tipo, exp in orden:
        m = re.search(exp, n)
        if m and m.start() < pos:
            mejor, pos = tipo, m.start()
    return mejor


TITULO_MUDO = _exp(
    r"diversas disposiciones", r"diversos? (?:cuerpos legales|ordenamientos|leyes)", r"otras disposiciones", r"outras providencias", r"varios cuerpos legales",
    r"en materia economica", r"modernizacion", r"desregulaci?on", r"medidas (?:urgentes|extraordinarias|para)", r"lavado de (?:dinero|activos)", r"codigo (?:penal|procesal|civil|de comercio|tributario|del trabajo)")


# En Brasil la ementa describe lo que hace la norma. Solo queda en duda cuando
# nombra un código o un paquete de medidas, o dice qué ley altera y no para qué.
EMENTA_MUDA = _exp(r"codigo (?:penal|civil|de processo|eleitoral|tributario|de defesa do consumidor)", r"crimes?\b .{0,40}organizad\w*", r"lavagem de (?:dinheiro|capitais)", r"outras providencias", r"livre comercio|acordo .{0,20}de comercio",
                   r"sistema financeiro", r"mercado de capitais|valores mobiliarios", r"(?:propaganda|pesquisas?|ilicitos) eleitora\w*", r"defesa da concorrencia", r"licitac\w+ e contrat\w+")
SIN_PROPOSITO = re.compile(r"(?:^|\. )altera (?:a|o|as|os) (?!.*\b(?:para|a fim de|de modo a|com o objetivo)\b)")


def ementa_muda(n: str, organismo: str = "") -> bool:
    # El tribunal electoral altera a menudo sus reglas internas: de él solo interesa lo electoral.
    return bool(EMENTA_MUDA.search(n) or "eleitoral" not in normalizar(organismo) and SIN_PROPOSITO.search(n))


def numeros_citados(texto: str) -> set[tuple[str, str, str]]:
    """Normas citadas en el texto: (clase, número sin puntos, año o "")."""
    n = normalizar(texto)
    citas = set()
    for m in re.finditer(
            r"\b(leyes|ley|lei|loi|decreto|dfl|resolucion|resolucao|medida provisoria)\b[a-z° ,ºª/-]{0,40}?\s*(?:n[°ºo.]*\s*)?"
            r"(\d{1,3}(?:\.\d{3})+|\d{1,6})(?!\d)(?:\s*[-/]\s*(\d{4}|\d{2})\b)?(?:,?\s*(?:de|del)\s+(?:\d{1,2}[°º]?\s+de\s+[a-z]+\s+(?:de|del)\s+)?(\d{4}))?", n):
        clase = "mp" if m[1][0] == "m" else "ley" if m[1][0] == "l" else "resolucion" if m[1].startswith("resol") else "decreto"
        anio = m[4] or m[3] or ""
        if len(m[2]) == 1 and not anio:
            continue
        citas.add((clase, m[2].replace(".", ""), f"20{anio}" if len(anio) == 2 else anio))
    return citas


def buscar_en_catalogo(citas: set, catalogo: list[tuple[str, str, str, str]], titulo: str = "") -> list[str]:
    """Fichas citadas. Las leyes se reconocen por número; los decretos y las
    resoluciones reinician su numeración cada año, así que exigen el mismo año."""
    # Países como México no numeran sus leyes: se reconocen por el nombre.
    ids = {ficha for clase, nombre, _, ficha in catalogo if clase == "nombre" and re.search(rf"\b{re.escape(nombre)}\b", titulo)}
    for clase, num, anio in citas:
        for c_clase, c_num, c_anio, ficha in catalogo:
            if (clase, num) != (c_clase, c_num):
                continue
            if anio and c_anio and anio != c_anio:
                continue
            if clase not in ("ley", "mp") and not (anio and c_anio):
                continue
            if clase == "ley" and len(num) < 4 and not (anio and c_anio):
                continue
            ids.add(ficha)
    return sorted(ids)


def clasificar(item: dict, catalogo: dict[str, list[tuple[str, str, str, str]]]) -> dict:
    """Decide sobre un ítem de fuente oficial. `catalogo` es {cc: [(clase, número, año, ficha)]}."""
    titulo, organismo = item.get("titulo", ""), item.get("organismo", "")
    n = normalizar(titulo)
    tipo = item.get("tipo") or tipo_de(titulo, item.get("numero", ""))
    # Algunas fuentes ya clasifican por tema; sirve cuando la ementa no lo dice.
    areas = areas_de(titulo) or item.get("areas_fuente", [])
    reg = regulador(organismo, titulo)
    propias = {c[:2] for c in numeros_citados(item.get("numero", ""))}
    afectadas = buscar_en_catalogo({c for c in numeros_citados(titulo) if c[:2] not in propias}, catalogo.get(item["cc"], []), n)
    r = {"tipo": tipo, "areas": areas or ([reg] if reg else []), "afecta": afectadas}
    es_ley = tipo in LEYES
    if item["cc"] == "br" and EMISORA.search(n):
        return {**r, "decision": "descartado", "motivo": "concesión de una emisora"}
    if not es_ley and PARTICULAR.search(n):
        return {**r, "decision": "descartado", "motivo": "acto particular o de gestión interna"}
    suya = buscar_en_catalogo(numeros_citados(item.get("numero", "")), catalogo.get(item["cc"], []))
    if suya and tipo != "proyecto":
        # Los decretos y resoluciones repiten número entre organismos: esos se
        # dejan en prioridad baja para comprobar que sea la misma norma.
        unica = item.get("numero_unico") or es_ley and any(c[0] == "ley" for c in numeros_citados(item.get("numero", "")))
        return {**r, "afecta": suya, "decision": "descartado" if unica else "revisar", "motivo": "ya tiene ficha" if unica else "mismo número que una ficha: comprobar si es la misma"}
    if CASUISTICOS.search(normalizar(organismo)) and not GENERAL.search(n):
        return {**r, "decision": "descartado", "motivo": "acto particular o de gestión interna"}
    if afectadas:
        return {**r, "decision": "cambio", "motivo": "menciona una norma con ficha"}
    if areas:
        if es_ley and PARTICULAR.search(n) and not DIGITAL.search(n):
            return {**r, "decision": "descartado", "motivo": "acto particular o de gestión interna"}
        return {**r, "decision": "candidato", "motivo": "materia en el título"}
    if re.match(r"circular \d+/\d{4},? dirigida a", n):
        return {**r, "areas": ["fintech"], "decision": "revisar", "motivo": "circular del banco central sin materia en el título"}
    if RESERVADO.search(n):
        return {**r, "areas": areas or ["fintech"], "decision": "revisar", "motivo": "norma financiera o antilavado cuyo título no dice qué cambia"}
    if reg:
        return {**r, "decision": "candidato", "motivo": "norma de un regulador de la materia"}
    if es_ley and PROTOCOLAR.search(n):
        return {**r, "decision": "descartado", "motivo": "ley protocolar, presupuestaria o de alcance particular"}
    if item["cc"] == "br":
        # Aquí las leyes y las resoluciones de reguladores generales siguen la misma regla.
        muda = (es_ley or item.get("ementa_completa")) and ementa_muda(n, organismo) and not PARTICULAR.search(n)
        return {**r, "decision": "revisar" if muda else "descartado", "motivo": "ementa que no revela la materia" if muda else "sin materia del sitio"}
    if es_ley and not PARTICULAR.search(n) or (tipo in CENTRALES and TITULO_MUDO.search(n)):
        return {**r, "decision": "revisar", "motivo": "ley o decreto cuyo título no revela la materia"}
    return {**r, "decision": "descartado", "motivo": "sin materia del sitio"}
