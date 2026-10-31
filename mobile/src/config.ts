// Adresse du backend. Chaque personne la met dans mobile/.env.local (non commité) :
//   EXPO_PUBLIC_API_URL=http://192.168.1.103:8000
// Le script setup.ps1 crée ce fichier avec l'adresse du PC.
export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? "http://192.168.1.100:8000";