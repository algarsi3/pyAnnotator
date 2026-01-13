import logging
import pandas as pd
from typing import Dict

from .utils.prisma.transcript import TranscriptCRUD


def get_ensembl_transcripts() -> list[str]:
    """
    Retrieve a list of unique Ensembl transcript IDs from assemblies 37 and 38.

    Returns:
        List of unique Ensembl transcript IDs.
    """
    from pybiomart import Server
    
    ensembl_sources = ["http://www.ensembl.org", "http://grch37.ensembl.org"]
    transcripts_df = pd.DataFrame(columns=["Transcript stable ID"])

    for host in ensembl_sources:
        try:
            server = Server(host=host)
            dataset = (server.marts['ENSEMBL_MART_ENSEMBL']
                            .datasets['hsapiens_gene_ensembl'])
            server_df = dataset.query(attributes=['ensembl_transcript_id'])
            # print("Transcripts from", host, ":", server_df.shape)
            transcripts_df = pd.concat([transcripts_df, server_df], ignore_index=True)
            transcripts_df = transcripts_df.drop_duplicates()
        except Exception as e:
            logging.warning(f'Error retrieving data from {host}: {e}')

    return transcripts_df['Transcript stable ID'].tolist()


def get_transcript_mappings(transcript_names: list) -> Dict[str, int]:
    """Get transcript name -> ID mappings from database.
    
    Args:
        transcript_names: List of transcript names to get mappings for
        
    Returns:
        Dictionary mapping transcript names to their integer IDs
    """
    import asyncio
    
    async def _async_get_mappings():
        transcript_crud = TranscriptCRUD()
        return await transcript_crud.get_mapping_for(transcript_names)
    
    return asyncio.run(_async_get_mappings())
