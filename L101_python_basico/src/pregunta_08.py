from ._data import read_records


def pregunta_08():
    """
    Repita la pregunta 7, pero ahora cada lista de letras debe contener cada
    letra una sola vez y estar ordenada alfabéticamente. Retorne una lista de
    tuplas `(valor, letras)` ordenada por el valor.

    Ejemplo del formato de la respuesta:

        [(0, ["C"]), (1, ["B", "E"]), (2, ["A", "E"]), ...]
    """

    letters_by_value = {}
    for record in read_records():
        letters_by_value.setdefault(record.value, set()).add(record.letter)
    return [
        (value, sorted(letters_by_value[value]))
        for value in sorted(letters_by_value)
    ]
