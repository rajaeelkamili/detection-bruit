/**
 * AudioWorkletProcessor pour SoundScope.
 *
 * Responsabilités :
 * 1. Lit sampleRate (fréquence matérielle du navigateur, typiquement 44.1 kHz ou 48 kHz).
 * 2. Rééchantillonne vers 16 000 Hz avec filtrage anti-aliasing (moyenne glissante sur fenêtre).
 * 3. Convertit en PCM Int16 Little-Endian.
 * 4. Accumule jusqu'à 1 600 échantillons (~100 ms d'audio à 16 kHz).
 * 5. Transmet l'ArrayBuffer sous forme transférable (zéro copie) au thread principal.
 */
class PcmWorkletProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.targetSampleRate = 16000;
    this.inputSampleRate = sampleRate; // fourni par AudioWorkletGlobalScope
    this.ratio = this.inputSampleRate / this.targetSampleRate;

    // Buffer d'accumulation d'entrée (float32)
    this.inputBuffer = [];
    // Index fractionnaire pour le rééchantillonnage
    this.sourceIndex = 0;

    // Buffer de sortie Int16 de 1600 échantillons (~100 ms)
    this.chunkSize = 1600;
    this.outputBuffer = new Int16Array(this.chunkSize);
    this.outputIndex = 0;
  }

  process(inputs) {
    const input = inputs[0];
    if (!input || !input[0] || input[0].length === 0) {
      return true;
    }

    const channelData = input[0]; // canal 0 (mono)
    for (let i = 0; i < channelData.length; i++) {
      this.inputBuffer.push(channelData[i]);
    }

    // Largeur de fenêtre anti-repliement (au moins le ratio de décimation)
    const windowSize = Math.max(1, Math.round(this.ratio));
    const halfWindow = Math.floor(windowSize / 2);

    // Tant qu'on a assez d'échantillons pour calculer une moyenne anti-repliement
    while (Math.floor(this.sourceIndex) + halfWindow < this.inputBuffer.length) {
      const center = Math.floor(this.sourceIndex);
      const start = Math.max(0, center - halfWindow);
      const end = Math.min(this.inputBuffer.length - 1, center + halfWindow);

      // Moyenne sur la fenêtre (filtre anti-aliasing passe-bas)
      let sum = 0;
      let count = 0;
      for (let j = start; j <= end; j++) {
        sum += this.inputBuffer[j];
        count++;
      }
      const filteredSample = count > 0 ? sum / count : 0;

      // Conversion float32 [-1.0, 1.0] -> Int16 [-32768, 32767]
      const clamped = Math.max(-1, Math.min(1, filteredSample));
      const int16Sample = clamped < 0 ? clamped * 32768 : clamped * 32767;

      this.outputBuffer[this.outputIndex++] = Math.round(int16Sample);

      // Quand on atteint 1600 échantillons (~100 ms)
      if (this.outputIndex >= this.chunkSize) {
        // Envoi en transférable pour zéro copie
        const bufferToSend = this.outputBuffer.buffer;
        this.port.postMessage(bufferToSend, [bufferToSend]);

        // Nouveau buffer pour le prochain chunk
        this.outputBuffer = new Int16Array(this.chunkSize);
        this.outputIndex = 0;
      }

      this.sourceIndex += this.ratio;
    }

    // Nettoyage des échantillons d'entrée consommés
    const consumed = Math.floor(this.sourceIndex);
    if (consumed > 0) {
      this.inputBuffer.splice(0, consumed);
      this.sourceIndex -= consumed;
    }

    return true;
  }
}

registerProcessor("pcm-worklet-processor", PcmWorkletProcessor);

