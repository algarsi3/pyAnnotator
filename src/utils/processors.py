
import re
import json
from typing import Union, Dict, Any

def parse_str(content: str, regex: Union[str, re.Pattern], type : str = 'match', json_output=False) -> Dict[str, Any]:
    '''
    Parses a string using a regular expression into a dictionary with keys for each group in the regex.

    Args:
        content (str, re.Pattern): The string to parse
        regex (str): The regex expression
        json_output (bool): If True, returns the dictionary as a JSON string, otherwise returns the dictionary
    
    Returns
        Dict[str, Any]: A dictionary with keys for each group in the regex
    '''
    if content is None:
        return dict()
    if isinstance(regex, str):
        cleaned_regex = clean_regex(regex) 
        regex = re.compile(cleaned_regex)
    elif not isinstance(regex, re.Pattern):
        raise TypeError("regex must be a string or a compiled regular expression pattern")
    
    if type == 'match':
        exp_match = regex.match(content)
    elif type == 'search':
        exp_match = regex.search(content)

    match = exp_match.groupdict() if exp_match else dict()
    if json_output:
        match = json.dumps(match, indent=4)

    return match


def clean_regex(regex: str) -> str:
    '''
    Clean regular expression from comments and whitespaces
    Args:
        regex (str): regex to clean
    Returns:
        str: regex cleaned
    '''
    # remove comments and whitespace
    regex = re.sub(r'#.*(?=\n)?', '', regex)  # remove comments
    regex = re.sub(r'\s+', '', regex)  # remove whitespace and newlines
    return regex

