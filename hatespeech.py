import tensorflow as tf
import string
import numpy as np
from nltk.stem import WordNetLemmatizer
import pickle
import speech_recognition as sr
from pydub import AudioSegment
from pydub.effects import low_pass_filter as lp, high_pass_filter as hp

# Load the model
# Some saved H5 models reference layer classes by name (e.g. 'LSTM').
# Ensure those classes are available during deserialization by passing
# a custom_objects mapping that points names to tf.keras layer classes.
#
# Try to import Keras utilities from `tensorflow.keras` first (runtime).
# Fall back to the standalone `keras` package if the workspace/editor
# cannot resolve `tensorflow.keras` (helps reduce Pylance warnings).
try:
    from tensorflow.keras import layers as _layers
    from tensorflow.keras.utils import register_keras_serializable
except Exception:
    try:
        # standalone keras
        import keras as _keras
        _layers = _keras.layers
        register_keras_serializable = _keras.utils.register_keras_serializable
    except Exception:
        # Minimal no-op fallback so the decorator usage below doesn't crash
        def register_keras_serializable(package=None, name=None):
            def _decorator(cls):
                return cls
            return _decorator

# Compatibility wrapper: some older saved models include kwargs like
# 'time_major' in LSTM configs which newer Keras LSTM __init__ doesn't
# accept. Provide a thin wrapper that strips unknown kwargs before
# delegating to the real implementation. Register it so Keras can
# locate it by module/class name during deserialization.
@register_keras_serializable(package='hatespeech')
class CompatLSTM(_layers.LSTM):
    @classmethod
    def from_config(cls, config):
        # Remove keys that cause incompatibilities
        config = dict(config)
        config.pop('time_major', None)
        return super().from_config(config)


_custom_objects = {
    'LSTM': CompatLSTM,
    'CompatLSTM': CompatLSTM,
    'Bidirectional': _layers.Bidirectional,
    'Embedding': _layers.Embedding,
    'Dense': _layers.Dense,
    'Dropout': _layers.Dropout,
    'Flatten': _layers.Flatten,
    'GRU': _layers.GRU,
    'SimpleRNN': _layers.SimpleRNN,
    'TimeDistributed': _layers.TimeDistributed,
}

model = tf.keras.models.load_model(r'assets\models\hatespeech.h5', custom_objects=_custom_objects)

# Tokenizer
with open(r"assets\tokenizer.pkl", "rb") as file:
    # The tokenizer pickle may reference `keras.preprocessing.text` (old keras
    # package path). Ensure that module name is available and points to the
    # tensorflow.keras implementation so unpickling succeeds.
    import sys as _sys
    try:
        import tensorflow.keras.preprocessing.text as _kpt
        _sys.modules.setdefault('keras.preprocessing.text', _kpt)
    except Exception:
        # Fall back to letting pickle attempt to import the original path
        pass
    tokenizer = pickle.load(file)

# Stop Words
with open(r"assets\english", "rt") as file:
    stop_words = file.read()

punctuations_list = string.punctuation
def remove_punctuations(text):
    temp = str.maketrans('', '', punctuations_list)
    return text.translate(temp)

def remove_stopwords(text):
    imp_words = []
 
    # Storing the important words
    for word in str(text).split():
 
        if word not in stop_words:
            # Let's Lemmatize the word as well
            # before appending to the imp_words list.
            lemmatizer = WordNetLemmatizer()
            lemmatizer.lemmatize(word)
            imp_words.append(word)
 
    output = " ".join(imp_words)
 
    return output

def predict(message):
    # Preprocess the message
    message = message.lower()
    message = remove_punctuations(message)
    message = remove_stopwords(message)

    # Tokenize and pad the message
    tokenized_message = tokenizer.texts_to_sequences([message])
    padded_message = tf.keras.preprocessing.sequence.pad_sequences(tokenized_message, maxlen=100)

    # Make predictions
    predictions = model.predict(padded_message)
    predicted_class = np.argmax(predictions)

    # # Map the predicted class to the corresponding label
    # label_mapping = {0: 'Hate Speech', 1: 'Offensive', 2: 'Neutral'}
    # predicted_label = label_mapping[predicted_class]

    return True if predicted_class == 2 else False

def detect_audio(filename):
    if filename.lower().split(".")[-1] != "wav":
        audio = AudioSegment.from_file(filename)
        audio.export(r"Files\audio.wav", format="wav")
    recognizer = sr.Recognizer()
    with sr.AudioFile(r"Files\audio.wav") as source:
        audio = recognizer.record(source)
    text = recognizer.recognize_whisper(audio)
    print(text)