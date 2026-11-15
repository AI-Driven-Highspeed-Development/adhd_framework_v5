from modules._libraries.l_words.words import split


def clean(text):
    return ' '.join(split(text))
