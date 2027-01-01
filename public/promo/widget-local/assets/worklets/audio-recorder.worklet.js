// This file contains the audio processing worklet code
class AudioRecorderProcessor extends AudioWorkletProcessor {
  constructor() {
    super();
    this.bufferSize = 4096; // Default buffer size
    this.port.onmessage = this.handleMessage.bind(this);
  }

  handleMessage(event) {
    if (event.data.type === 'configure') {
      this.bufferSize = event.data.bufferSize || this.bufferSize;
    }
  }

  process(inputs, outputs, parameters) {
    // Get input data - we only care about first input, first channel
    const input = inputs[0];
    if (input.length > 0) {
      const inputChannel = input[0];
      if (inputChannel.length > 0) {
        // Send the audio data to the main thread
        this.port.postMessage({
          type: 'audioData',
          audioData: inputChannel.slice(0)
        });
      }
    }
    // Return true to keep the processor alive
    return true;
  }
}

registerProcessor('audio-recorder-processor', AudioRecorderProcessor); 