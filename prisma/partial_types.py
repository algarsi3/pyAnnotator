
from prisma.models import Source


Source.create_partial('SourceDataclass', exclude={'id', 'created_at', 'updated_at'})



