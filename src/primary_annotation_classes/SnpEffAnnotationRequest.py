
from .PrimaryAnnotationRequest import PrimaryAnnotationRequest

class SnpEffAnnotationRequest(PrimaryAnnotationRequest):
    '''
    Request to annotate with SnpEff

    Args:
        max_mem_allocation (int): Maximum memory allocation for the annotation process
        snpeff_jar_path (str): Path to the snpEff jar file
        assembly_database (str): Assembly database to use for annotation
        input_file_path (str): Path to the input file
        output_file_path (str): Path to the output file

    Attributes:
        snpeff_jar_path (str): Path to the snpEff jar file
        assembly_database (str): Assembly database to use for annotation
    
    '''

    def __init__(self, max_mem_allocation, snpeff_jar_path, assembly_database, input_file_path, output_file_path):
        super().__init__(
            max_mem_allocation,
            [
                ' -noLog', '-canon', '-q', '-no-downstream', '-no-upstream', '-noStats',
                '-no-intergenic', '-nodownload', '-noMotif', '-noNextProt'
            ],
            input_file_path,
            output_file_path
        )
        self.snpeff_jar_path = snpeff_jar_path
        self.assembly_database = assembly_database

    def generate_annotation_command(self) -> str:
        '''
        Build the snpEff annotation command as string

        Returns:
            str: The snpEff annotation command
        '''
        # If value specified, it creates the command portion for allocating memory
        max_memory = f'-Xmx{self.max_mem_allocation}g' if self.max_mem_allocation else ''
        annotation_command = (
            f'java {max_memory} -jar {self.snpeff_jar_path}'
            f'{" ".join(self.params)} '
            f'{self.assembly_database} '
            f'{self.input_file_path} '
            f'> '
            f'{self.output_file_path}'
        )

        return annotation_command
    
    def generate_base_command(self) -> str:
        '''
        Build the snpEff annotation command without output redirection for streaming.

        Returns:
            str: The base snpEff annotation command
        '''
        max_memory = f'-Xmx{self.max_mem_allocation}g' if self.max_mem_allocation else ''

        return (
            f'java {max_memory} -jar {self.snpeff_jar_path}'
            f'{" ".join(self.params)} '
            f'{self.assembly_database} '
            f'{self.input_file_path}'
        )
