
from .PrimaryAnnotationRequest import PrimaryAnnotationRequest

from delphi_utils.exceptions import DelfosFileNotFoundError

class SnpSiftAnnotationRequest(PrimaryAnnotationRequest):
    '''
    Request to annotate with SnpSift

    Args:
        max_mem_allocation (int): Maximum memory allocation for the process
        snpsift_jar_path (str): Path to the snpSift jar file
        database_file_path (str): Path to the database file
        input_file_path (str): Path to the input file
        output_file_path (str): Path to the output file

    Attributes:
        snpsift_jar_path (str): Path to the snpSift jar file
        database_file_path (str): Path to the database file
    '''

    def __init__(
            self,
            max_mem_allocation,
            snpsift_jar_path,
            database_file_path,
            input_file_path,
            output_file_path
        ):
        super().__init__(
            max_mem_allocation,
            ["-noLog"],
            input_file_path,
            output_file_path,
        )
        self.snpsift_jar_path = snpsift_jar_path
        self.database_file_path = database_file_path

    def generate_annotation_command(self) -> str:
        '''
        Build the snpSift annotation command as string

        Returns:
            str: The snpSift annotation command
        '''
        # If value specified, it creates the command portion for allocating memory
        max_memory = f'-Xmx{self.max_mem_allocation}g' if self.max_mem_allocation else ''
        return (
            f'java {max_memory} -jar {self.snpsift_jar_path} annotate '
            f'{" ".join(self.params)} '
            f'{self.database_file_path} '
            f'{self.input_file_path} '
            f'> '
            f'{self.output_file_path}'
        )
    
    def execute(self):
        if not self.database_file_path.exists():
            raise DelfosFileNotFoundError(self.database_file_path)

        return super().execute()
