"""Spanish (es) content pack.

Spanish-speaking patients are the largest language group safety-net
clinics serve (promotores de salud model). Every user-facing layer —
safety refusals, newcomer tips, cost tips, glossary — carries Spanish
alongside English and Chinese. Translations are plain-language and
should be reviewed by native-speaking community health workers before
production use.
"""

SAFETY_MESSAGES_ES = {
    "emergency": ("Esto parece urgente. Llame al 911 o vaya a la sala de "
                  "emergencias más cercana."),
    "clinical": ("Puedo ayudar con trámites de la clínica (citas, recetas, "
                 "documentos), pero no puedo dar consejos médicos. "
                 "Comuníquese con el personal de la clínica o su médico."),
    "eligibility": ("No puedo determinar su elegibilidad, pero puedo "
                    "mostrarle la lista de documentos y dónde solicitar."),
}

NEWCOMER_TIPS_ES = {
    "primary-care-first": (
        "Empiece con atención primaria, no con el hospital",
        "En EE. UU., un médico de atención primaria o una clínica "
        "comunitaria es la puerta de entrada: tratan la mayoría de los "
        "problemas y lo refieren a especialistas cuando hace falta. Ir "
        "directo a un hospital o especialista suele costar mucho más y "
        "puede no estar cubierto sin una referencia."),
    "appointment-culture": (
        "Las citas son la norma; sin cita hay pocos espacios",
        "Las clínicas en EE. UU. atienden principalmente con cita, "
        "reservada días o semanas antes. Hay espacios el mismo día, "
        "pero se llenan temprano: llame en cuanto abra la clínica. "
        "Faltar sin cancelar puede generar cargos o perder su lugar."),
    "er-vs-urgent-care": (
        "Emergencias es para urgencias graves; urgent care es más barato",
        "Llame al 911 si es una emergencia que pone en peligro la vida. "
        "Para problemas urgentes pero no graves (heridas menores, "
        "fiebre, infecciones), los centros de urgent care son más "
        "rápidos y mucho más baratos que la sala de emergencias."),
    "no-insurance-sliding-scale": (
        "No tener seguro no significa no recibir atención",
        "Los centros de salud comunitarios (FQHC) atienden sin importar "
        "el seguro o la capacidad de pago, con tarifas según sus "
        "ingresos. Traiga identificación con foto y comprobante de "
        "ingresos si lo tiene. El personal también puede ayudarle a "
        "solicitar Medicaid u otra cobertura gratis."),
    "insurance-network": (
        "Verifique la red antes de ir; la factura llega después",
        "El seguro en EE. UU. normalmente solo paga médicos dentro de la "
        "red, y puede haber deducible y copagos. Por lo general no paga "
        "el precio completo en la visita: la clínica factura al seguro "
        "y luego le envía el estado de cuenta. Confirme siempre que el "
        "médico esté en su red antes de reservar."),
    "pharmacy-refills": (
        "Las recetas y renovaciones pasan por la farmacia",
        "Muchos medicamentos de venta libre en otros países requieren "
        "receta en EE. UU., incluidos los antibióticos. Pida las "
        "renovaciones días antes de que se acaben y traiga su lista de "
        "medicamentos o los frascos a cada visita."),
    "free-interpreter": (
        "Intérprete gratis es su derecho: pídalo al reservar",
        "Las clínicas que reciben fondos federales deben ofrecer ayuda "
        "gratuita en su idioma. Pida un intérprete en español cuando "
        "reserve la cita, no al llegar, y no dependa de niños o "
        "familiares para interpretar información médica."),
    "preventive-care": (
        "La atención preventiva es parte del sistema",
        "La visita preventiva anual, las vacunas y las pruebas de "
        "detección (presión arterial, diabetes, cáncer) son rutina y a "
        "menudo gratuitas con seguro. Su médico lleva el control de lo "
        "que le toca; no necesita síntomas para ir."),
}

COST_TIPS_ES = {
    "financial-assistance": (
        "Pregunte por asistencia financiera antes de pagar",
        "Los hospitales sin fines de lucro deben tener políticas de "
        "asistencia financiera que pueden reducir o eliminar facturas "
        "según sus ingresos, pero normalmente hay que solicitarla. Pida "
        "la solicitud y una factura detallada, y no pague con tarjeta "
        "de crédito antes de revisar sus opciones."),
    "cash-price-and-estimate": (
        "Pregunte el precio en efectivo y pida un estimado",
        "Los hospitales deben publicar precios, incluido el precio con "
        "descuento en efectivo, y los pacientes sin seguro pueden pedir "
        "un estimado de buena fe antes de la atención programada. El "
        "precio en efectivo suele ser mucho menor que el facturado."),
    "pharmacy-savings": (
        "Pregunte por precios 340B y descuentos en farmacia",
        "Los centros de salud comunitarios y muchos hospitales de red de "
        "seguridad participan en el programa federal 340B, que puede "
        "abaratar mucho los medicamentos recetados. Los genéricos y "
        "listas de $4 también ayudan: pregunte en la farmacia."),
    "payment-plan": (
        "Los planes de pago suelen ser sin intereses: pregunte",
        "Hospitales y clínicas suelen ofrecer planes de pago sin "
        "intereses. Acordar un plan que pueda pagar lo protege mejor "
        "que ignorar la factura, que puede ir a cobranzas. Pida los "
        "términos por escrito."),
}

GLOSSARY_ES = {
    "hypertension": ("hipertensión", "Presión arterial alta de forma constante; normalmente sin síntomas.", "Me dijeron que tengo la presión alta."),
    "fasting": ("en ayunas", "No comer ni beber (excepto agua) 8-12 horas antes de un análisis de sangre.", "¿Necesito estar en ayunas para esta prueba?"),
    "referral": ("referencia", "Su médico de atención primaria lo envía a un especialista.", "¿Necesito una referencia para ver a un especialista?"),
    "chronic / acute": ("crónico / agudo", "Crónico = a largo plazo; agudo = repentino y de corto plazo.", "Este dolor empezó de repente ayer."),
    "dosage": ("dosis", "Cuánto medicamento y con qué frecuencia.", "¿Cuántas veces al día debo tomar esto?"),
    "side effect": ("efecto secundario", "Un efecto no deseado de un medicamento.", "Desde que tomo este medicamento me siento mareado."),
    "screening": ("prueba de detección", "Exámenes en personas sanas para detectar enfermedades temprano.", "¿Qué pruebas de detección me tocan?"),
    "follow-up": ("cita de seguimiento", "Una visita de regreso para revisar el progreso.", "¿Cuándo debo volver para el seguimiento?"),
}
