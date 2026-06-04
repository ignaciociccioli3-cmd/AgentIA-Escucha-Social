import type { Category, NewsOpinionItem, Sentiment } from "@/lib/pba/types";

type RegionSeed = {
  municipalityId: string;
  municipalityName: string;
  electoralSectionId: string;
  electoralSectionName: string;
  positive: number;
  medium: number;
  negative: number;
};

const categoryCycle: Category[] = [
  "seguridad",
  "transporte",
  "politica_municipal",
  "transito",
  "educacion",
  "vivienda",
  "inflacion",
  "salud",
];

const sources = [
  "Portal Bonaerense",
  "Radio Provincia",
  "Diario Regional",
  "Agencia Local",
  "Canal 7 Noticias",
  "Observatorio Vecinal",
];

const seeds: RegionSeed[] = [
  {
    municipalityId: "la-plata",
    municipalityName: "La Plata",
    electoralSectionId: "capital",
    electoralSectionName: "Sección Electoral Capital",
    positive: 52,
    medium: 24,
    negative: 24,
  },
  {
    municipalityId: "vicente-lopez",
    municipalityName: "Vicente López",
    electoralSectionId: "primera",
    electoralSectionName: "Sección Electoral Primera",
    positive: 58,
    medium: 28,
    negative: 14,
  },
  {
    municipalityId: "san-isidro",
    municipalityName: "San Isidro",
    electoralSectionId: "primera",
    electoralSectionName: "Sección Electoral Primera",
    positive: 46,
    medium: 34,
    negative: 20,
  },
  {
    municipalityId: "tigre",
    municipalityName: "Tigre",
    electoralSectionId: "primera",
    electoralSectionName: "Sección Electoral Primera",
    positive: 38,
    medium: 32,
    negative: 30,
  },
  {
    municipalityId: "moreno",
    municipalityName: "Moreno",
    electoralSectionId: "primera",
    electoralSectionName: "Sección Electoral Primera",
    positive: 18,
    medium: 24,
    negative: 58,
  },
  {
    municipalityId: "merlo",
    municipalityName: "Merlo",
    electoralSectionId: "primera",
    electoralSectionName: "Sección Electoral Primera",
    positive: 22,
    medium: 33,
    negative: 45,
  },
  {
    municipalityId: "lanus",
    municipalityName: "Lanús",
    electoralSectionId: "tercera",
    electoralSectionName: "Sección Electoral Tercera",
    positive: 28,
    medium: 30,
    negative: 42,
  },
  {
    municipalityId: "quilmes",
    municipalityName: "Quilmes",
    electoralSectionId: "tercera",
    electoralSectionName: "Sección Electoral Tercera",
    positive: 31,
    medium: 34,
    negative: 35,
  },
  {
    municipalityId: "la-matanza",
    municipalityName: "La Matanza",
    electoralSectionId: "tercera",
    electoralSectionName: "Sección Electoral Tercera",
    positive: 17,
    medium: 25,
    negative: 58,
  },
  {
    municipalityId: "lomas-de-zamora",
    municipalityName: "Lomas de Zamora",
    electoralSectionId: "tercera",
    electoralSectionName: "Sección Electoral Tercera",
    positive: 27,
    medium: 43,
    negative: 30,
  },
  {
    municipalityId: "general-pueyrredon",
    municipalityName: "General Pueyrredón",
    electoralSectionId: "quinta",
    electoralSectionName: "Sección Electoral Quinta",
    positive: 55,
    medium: 25,
    negative: 20,
  },
  {
    municipalityId: "tandil",
    municipalityName: "Tandil",
    electoralSectionId: "quinta",
    electoralSectionName: "Sección Electoral Quinta",
    positive: 61,
    medium: 26,
    negative: 13,
  },
  {
    municipalityId: "bahia-blanca",
    municipalityName: "Bahía Blanca",
    electoralSectionId: "sexta",
    electoralSectionName: "Sección Electoral Sexta",
    positive: 33,
    medium: 42,
    negative: 25,
  },
  {
    municipalityId: "olavarria",
    municipalityName: "Olavarría",
    electoralSectionId: "septima",
    electoralSectionName: "Sección Electoral Séptima",
    positive: 41,
    medium: 38,
    negative: 21,
  },
  {
    municipalityId: "junin",
    municipalityName: "Junín",
    electoralSectionId: "cuarta",
    electoralSectionName: "Sección Electoral Cuarta",
    positive: 29,
    medium: 40,
    negative: 31,
  },
  {
    municipalityId: "pergamino",
    municipalityName: "Pergamino",
    electoralSectionId: "segunda",
    electoralSectionName: "Sección Electoral Segunda",
    positive: 44,
    medium: 36,
    negative: 20,
  },
];

const titles: Record<Category, Record<Sentiment, string[]>> = {
  seguridad: {
    positiva: ["Refuerzan patrullajes y bajan reclamos vecinales", "Vecinos destacan nuevas cámaras en accesos"],
    media: ["El municipio presentó un plan integral de prevención", "Debaten cambios en corredores nocturnos"],
    negativa: ["Crecen los reclamos por robos en barrios comerciales", "Vecinos piden más presencia policial"],
  },
  transporte: {
    positiva: ["Mejoras en frecuencias generan buena recepción", "Nueva parada ordena el tránsito de colectivos"],
    media: ["Analizan reordenamiento de líneas locales", "Usuarios esperan definiciones sobre recorridos"],
    negativa: ["Quejas por demoras y unidades fuera de servicio", "Reclamos por aumentos y baja frecuencia"],
  },
  politica_municipal: {
    positiva: ["Buena recepción a nuevas obras municipales", "El anuncio local suma apoyo en redes"],
    media: ["El concejo debate prioridades presupuestarias", "Funcionarios presentan balance de gestión"],
    negativa: ["Críticas por falta de respuestas a reclamos barriales", "Oposición cuestiona prioridades del municipio"],
  },
  transito: {
    positiva: ["Nuevo operativo mejora circulación en el centro", "Señalización renovada reduce conflictos viales"],
    media: ["Evalúan cambios de mano en avenidas principales", "Campaña vial divide opiniones vecinales"],
    negativa: ["Malestar por embotellamientos en hora pico", "Vecinos reclaman controles por picadas y estacionamiento"],
  },
  educacion: {
    positiva: ["Escuelas valoran entrega de equipamiento", "Avanza obra escolar esperada por familias"],
    media: ["Comunidad educativa debate calendario y recursos", "Reunión por infraestructura escolar"],
    negativa: ["Familias reclaman arreglos urgentes en aulas", "Preocupa falta de vacantes y mantenimiento"],
  },
  vivienda: {
    positiva: ["Entregan escrituras y regularizan barrios", "Nuevo plan habitacional suma expectativas"],
    media: ["Debaten criterios para urbanización de barrios", "Relevan demanda habitacional local"],
    negativa: ["Aumentan quejas por alquileres y acceso a vivienda", "Vecinos piden soluciones ante obras demoradas"],
  },
  inflacion: {
    positiva: ["Ferias locales contienen precios en productos básicos", "Comercios adhieren a descuentos barriales"],
    media: ["Consumidores comparan precios en la región", "El consumo local sigue con señales mixtas"],
    negativa: ["Preocupación por subas en alimentos y tarifas", "Comerciantes y vecinos cuestionan nuevos aumentos"],
  },
  salud: {
    positiva: ["Nueva guardia mejora atención de pacientes", "Campaña sanitaria recibe apoyo comunitario"],
    media: ["Hospitales informan cambios de turnos", "Salitas coordinan operativo de vacunación"],
    negativa: ["Reclamos por turnos demorados y falta de insumos", "Vecinos piden más ambulancias y atención"],
  },
};

export const pbaSentimentMock: NewsOpinionItem[] = buildMockItems();

function buildMockItems(): NewsOpinionItem[] {
  const items: NewsOpinionItem[] = [];
  for (const seed of seeds) {
    addItems(items, seed, "positiva", seed.positive);
    addItems(items, seed, "media", seed.medium);
    addItems(items, seed, "negativa", seed.negative);
  }
  return items;
}

function addItems(
  items: NewsOpinionItem[],
  seed: RegionSeed,
  sentiment: Sentiment,
  count: number,
) {
  for (let index = 0; index < count; index += 1) {
    const category = categoryCycle[(index + sentiment.length + seed.municipalityId.length) % categoryCycle.length];
    const titleOptions = titles[category][sentiment];
    const publishedAt = new Date(Date.UTC(2026, 4, 1 + ((index * 3 + seed.municipalityId.length) % 31), 13, index % 60));
    items.push({
      id: `${seed.municipalityId}-${sentiment}-${index}`,
      title: `${titleOptions[index % titleOptions.length]} en ${seed.municipalityName}`,
      summary: "Registro mock preparado para reemplazo por API real de noticias/opiniones territoriales.",
      source: sources[(index + seed.municipalityId.length) % sources.length],
      publishedAt: publishedAt.toISOString(),
      municipalityId: seed.municipalityId,
      municipalityName: seed.municipalityName,
      electoralSectionId: seed.electoralSectionId,
      electoralSectionName: seed.electoralSectionName,
      category,
      sentiment,
      sentimentScore: sentiment === "positiva" ? 0.65 : sentiment === "negativa" ? -0.7 : 0.05,
    });
  }
}
