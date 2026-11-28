from ._data import read_records


def pregunta_05():
    """
    Para cada letra de la primera columna (`letter`), encuentre el valor
    máximo y el valor mínimo de la segunda columna (`value`). Retorne una lista
    de tuplas `(letra, máximo, mínimo)` ordenada alfabéticamente por la letra.

    Ejemplo del formato de la respuesta:

        [("A", 9, 2), ("B", 9, 1), ...]
    """

    ranges = {}
    for record in read_records():
        if record.letter not in ranges:
            ranges[record.letter] = [record.value, record.value]
        else:
            ranges[record.letter][0] = max(ranges[record.letter][0], record.value)
            ranges[record.letter][1] = min(ranges[record.letter][1], record.value)
    return [
        (letter, maximum, minimum)
        for letter, (maximum, minimum) in sorted(ranges.items())
    ]
