// Contenu du site, tiré de la plateforme de marque Minara Digital v1.0.
// Modifier ici le texte ; la mise en page est dans src/components.

export const contact = {
  email: 'contact.minara01@gmail.com',
  whatsapp: '07 81 58 42 48',
  whatsappUrl: 'https://wa.me/212781584248',
};

// À REMPLIR quand Sirakoura sera en ligne (laisser vide = « Lien bientôt disponible »).
export const sirakouraUrl = '';

export const piliers = [
  { id: 'mission', label: 'Mission', text: "Concevoir des initiatives, des services et des solutions qui facilitent l'apprentissage, l'accompagnement des parcours et la résolution de problèmes concrets." },
  { id: 'vision', label: 'Vision', text: 'Devenir un acteur reconnu pour sa capacité à associer développement humain et innovation technologique.' },
  { id: 'raison', label: "Raison d'être", text: "Faciliter le passage entre un besoin, une possibilité et sa concrétisation." },
  { id: 'promesse', label: 'Promesse', text: 'Transformer les besoins et les ambitions en possibilités concrètes.' },
];

export const valeurs = [
  { nom: 'Accessibilité', text: 'Rendre les connaissances et les possibilités plus accessibles.' },
  { nom: 'Utilité', text: "Répondre à des besoins réels, pas innover pour innover." },
  { nom: 'Rigueur', text: 'Des solutions fiables, documentées et cohérentes.' },
  { nom: 'Progression', text: "Apprendre en continu et s'améliorer." },
  { nom: 'Innovation', text: 'Explorer de nouvelles approches et technologies.' },
  { nom: 'Engagement', text: 'Prendre au sérieux les besoins des personnes et des communautés.' },
];

export const poles = [
  {
    id: 'former', verbe: 'Former', titre: 'Formation et ressources pédagogiques',
    resume: 'Transmettre des connaissances.',
    items: ['Formations', 'Ressources pédagogiques', 'Vulgarisation scientifique', 'Compétences numériques', 'Contenus éducatifs'],
  },
  {
    id: 'accompagner', verbe: 'Accompagner', titre: 'Suivi et accompagnement',
    resume: 'Accompagner les personnes dans leurs parcours.',
    items: ['Suivi des apprenants', 'Accompagnement pédagogique', 'Suivi de progression', 'Évaluation', 'Accompagnement de projets'],
  },
  {
    id: 'orienter', verbe: 'Orienter', titre: 'Conseil et orientation',
    resume: "Faciliter l'accès aux opportunités.",
    items: ['Orientation académique', 'Information sur les parcours', "Recherche d'opportunités", 'Structuration de projets', 'Conseil'],
  },
  {
    id: 'concevoir', verbe: 'Concevoir', titre: 'Solutions numériques et innovation',
    resume: 'Concevoir des solutions numériques utiles et accessibles.',
    items: ['Applications web et mobiles', 'Plateformes', 'Automatisation', 'Données', 'Intelligence artificielle', "Outils pour l'éducation"],
  },
];

export const publics = {
  personnes: ['Étudiants et élèves', 'Jeunes diplômés', "En recherche d'orientation", 'En montée de compétences', 'Apprenants'],
  organisations: ["Établissements d'enseignement", 'Associations éducatives', 'Organismes de formation', 'Structures à besoins numériques'],
};

export const canaux = [
  { nom: 'WhatsApp', role: 'Échanges avec la communauté', url: '' },
  { nom: 'TikTok', role: 'Contenus courts et vulgarisation', url: '' },
];
export const canauxAVenir = ['LinkedIn', 'Facebook', 'Instagram', 'YouTube'];
