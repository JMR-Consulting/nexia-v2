"""Dígito verificador del RUC (módulo 11 de SUNAT): pesos 5,4,3,2,7,6,5,4,3,2 sobre los diez primeros dígitos."""
PESOS = (5, 4, 3, 2, 7, 6, 5, 4, 3, 2)


def ruc_valido(ruc: str) -> bool:
    if len(ruc) != 11 or not ruc.isdigit():
        return False
    resto = 11 - sum(int(d) * p for d, p in zip(ruc[:10], PESOS)) % 11
    return int(ruc[10]) == resto % 10
