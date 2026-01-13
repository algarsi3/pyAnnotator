
from abc import abstractmethod
import subprocess
from pathlib import Path
from sys import stdout
from typing import Optional


class PrimaryAnnotationRequest:
    '''
    Represents a primary annotation request, 
    composed by the common arguments which a SnpEff and SnpSift annotation needs to be executed
    
    '''
    def __init__(
            self,
            max_mem_allocation,
            params,
            input_file_path,
            output_file_path
    ):
        self.max_mem_allocation = max_mem_allocation
        self.params = params
        self.input_file_path = input_file_path
        self.output_file_path = output_file_path

    @abstractmethod
    def generate_annotation_command(self):
        pass

    @abstractmethod
    def generate_base_command(self):
        pass

    def execute(self, streaming: bool = False):
        """
        Execute the annotation command.
        
        Args:
            streaming: If True, return a subprocess.Popen for streaming. If False, execute normally.
            output_file_path: Optional path to write output (only used with streaming=True).
            
        Returns:
            None if streaming=False, subprocess.Popen if streaming=True
        """
        
        base_command = self.generate_base_command()
            
        if self.output_file_path:
            # Stream to file
            if streaming:
                # Use base command without redirection for streaming

                with open(self.output_file_path, 'w', encoding='utf-8') as outfile:
                    process = subprocess.Popen(
                        base_command,
                        # shell=True,
                        stdout=outfile,
                        # stderr=subprocess.PIPE,
                        text=True
                    )

                    stdout, stderr = process.communicate()
                    
                    if process.returncode != 0:
                        error_msg = f"Annotation command failed with exit code {process.returncode}"
                        if stderr:
                            error_msg += f"\nSTDERR: {stderr}"
                        raise RuntimeError(error_msg)
            
            else:
                # Original file-based execution
                command = self.generate_annotation_command()
                result = subprocess.run(command, shell=True, capture_output=True, text=True, check=True)
                
                if result.returncode != 0:
                    error_msg = f"Annotation command failed with exit code {result.returncode}"
                    if result.stderr:
                        error_msg += f"\nSTDERR: {result.stderr}"
                    if result.stdout:
                        error_msg += f"\nSTDOUT: {result.stdout}"
                    error_msg += f"\nCommand: {command}"
                    raise RuntimeError(error_msg)
            
        else:
            # Return process for piping to other processes
            process = subprocess.Popen(
                base_command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            return process
        

