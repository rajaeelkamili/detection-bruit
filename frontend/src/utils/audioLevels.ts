/**
 * Utilitaires acoustiques — calcul de niveau dB et encodage WAV.
 *
 * Formule identique à noise_detect/levels.py :
 *   CALIB_OFFSET_DB = 90.0
 *   MAX_DB = 120.0
 *   RMS = sqrt(mean(x^2))
 *   dBFS = 20 * log10(max(RMS, 1e-9))
 *   dB = min(max(dBFS + CALIB_OFFSET_DB, 0.0), MAX_DB)
 */

export const CALIB_OFFSET_DB = 90.0;
export const MAX_DB = 120.0;
export const SILENCE_DB = 43.0;

/** Calcule le niveau RMS en dBFS (valeurs négatives jusqu'à 0 dBFS). */
export function rmsDbfs(samples: Float32Array): number {
  if (samples.length === 0) return 20.0 * Math.log10(1e-9);
  let sumSq = 0;
  for (let i = 0; i < samples.length; i++) {
    sumSq += samples[i] * samples[i];
  }
  const rms = Math.sqrt(sumSq / samples.length);
  return 20.0 * Math.log10(Math.max(rms, 1e-9));
}

/** Calcule le niveau estimé en dB, borné entre 0 et MAX_DB (exactement comme to_db()). */
export function calculateLiveDb(
  samples: Float32Array,
  offset: number = CALIB_OFFSET_DB
): number {
  const dbfs = rmsDbfs(samples);
  const db = Math.min(Math.max(dbfs + offset, 0.0), MAX_DB);
  return Math.round(db * 10) / 10;
}

/** Encode un tableau d'échantillons PCM Int16 en fichier WAV valide (Blob). */
export function encodeWavBlob(int16Samples: Int16Array, sampleRate: number = 16000): Blob {
  const numChannels = 1;
  const bytesPerSample = 2; // Int16
  const dataByteLength = int16Samples.length * bytesPerSample;
  const buffer = new ArrayBuffer(44 + dataByteLength);
  const view = new DataView(buffer);

  // En-tête RIFF
  writeString(view, 0, "RIFF");
  view.setUint32(4, 36 + dataByteLength, true);
  writeString(view, 8, "WAVE");

  // Sous-morceau "fmt "
  writeString(view, 12, "fmt ");
  view.setUint32(16, 16, true); // taille chunk fmt
  view.setUint16(20, 1, true); // AudioFormat 1 = PCM
  view.setUint16(22, numChannels, true);
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * numChannels * bytesPerSample, true); // ByteRate
  view.setUint16(32, numChannels * bytesPerSample, true); // BlockAlign
  view.setUint16(34, bytesPerSample * 8, true); // BitsPerSample

  // Sous-morceau "data"
  writeString(view, 36, "data");
  view.setUint32(40, dataByteLength, true);

  // Écriture des échantillons
  let offset = 44;
  for (let i = 0; i < int16Samples.length; i++) {
    view.setInt16(offset, int16Samples[i], true);
    offset += 2;
  }

  return new Blob([buffer], { type: "audio/wav" });
}

function writeString(view: DataView, offset: number, string: string) {
  for (let i = 0; i < string.length; i++) {
    view.setUint8(offset + i, string.charCodeAt(i));
  }
}

