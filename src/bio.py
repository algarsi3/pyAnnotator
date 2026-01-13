
from typing import Dict, Any
from shapely import wkt, geometry

from .utils.processors import parse_str, clean_regex


def parse_hgvs(hgvs: str, regex : str = None) -> Dict[str, Any]:
    '''
    Parses an HGVS expression into a dictionary with keys for the original reference, type, position, and edit.

    Args:
        hgvs (str): The HGVS expression to parse
        regex (str): The regex expression
    '''
    if not isinstance(hgvs, str):
        return None
    
    if regex is None: regex = HGVS_REGEX_DICT['complete']

    match = parse_str(hgvs, regex)

    return match if match else None

def parse_hgvs_protein(hgvs: str) -> Dict[str, Any]:
    '''
    Parses a protein HGVS expression into a dictionary with keys for the original reference, type, position, and edit.

    Args:
        hgvs (str): The HGVS expression to parse
    '''
    match = parse_hgvs(hgvs, regex = HGVS_REGEX_DICT['protein'])
    return match

def build_hgvs_regex_dict() -> Dict[str, str]:
    '''
    Builds a dictionary with the different types of regex for HGVS.

    Returns:
        dict: Dictionary with the keys for the HGVS regex.
    '''
    hgvs_regex_dict = dict()

    hgvs_regex_dict['coding'] = r'''
        (?P<Original>
            (?P<Sequence>
                [\d\w\.]*?                          # everything up to the first colon
            )
            :?
            (?P<Type>
                c                                   # c for coding, p for protein
            )
            \.                                      # dot
            (?:
                (?P<Pos1>\d+)(?:_(?P<Pos2>\d+))?    # position 1 and 2, 2 only have value if range
                |
                (?P<Alt>\w+\d+\w*)?                 # alternative allele (e.g. p.R206, p.R206C, etc.)
            )
            (?P<Edit>[A-Z]>[A-Z]+)                  # the edit (e.g. G>A, del, delT, insA, etc.)
        )
        '''
    
    hgvs_regex_dict['protein'] = r'''
        (?P<Original>
            (?P<Sequence>
                [\d\w\.]*?                          # everything up to the first colon
            )
            :?
            (?P<Type>
                p                                   # c for coding, p for protein
            )
            \.                                      # dot
            (?:
                (?P<Ref>[a-zA-Z]+)(?P<Pos>\d+)(?P<Alt>[a-zA-Z_]*)?    # position 1 and 2, 2 only have value if range
            )
        )
        '''
    
    hgvs_regex_dict['complete'] = r'''
        (?P<Original>
            (?P<Sequence>
                [\d\w\.]*?                          # everything up to the first colon
            )
            :?                                      # colon 
            (?P<Type>
                c|p                                 # c for coding, p for protein
            )
            \.                                      # dot
            (?:
                (?P<Pos1>\d+)(?:_(?P<Pos2>\d+))?    # position 1 and 2, 2 only have value if range
                |
                (?P<Alt>\w+\d+\w*)?                 # alternative allele (e.g. p.R206, p.R206C, etc.)
            )
            (?P<Edit>[A-Z]>[A-Z]|[a-z]+[A-Z]*)?     # the edit (e.g. G>A, del, delT, insA, etc.)
        )
        '''
    
    for key, value in hgvs_regex_dict.items():
        hgvs_regex_dict[key] = clean_regex(value)

    return hgvs_regex_dict

HGVS_REGEX_DICT = build_hgvs_regex_dict()