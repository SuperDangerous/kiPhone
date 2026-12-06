"""Extract Insee city names, codes and municipal populations from the official 2023 download."""
import csv,gzip,hashlib,io,json,sys
from pathlib import Path
from zipfile import ZipFile
out=Path(__file__).parent
path=Path(sys.argv[1])
with ZipFile(path) as z:
    r=csv.DictReader(io.StringIO(z.read('donnees_communes.csv').decode('utf-8-sig')),delimiter=';')
    communes=sorted([[row['Commune'],row['COM'],int(row['PMUN'])] for row in r],key=lambda r:r[1])
# This file gives Paris, Lyon and Marseille by municipal arrondissement.
# Those districts are disjoint and cover their parent commune.
for name,code,start,count in [('Paris','75056',75101,20),('Lyon','69123',69381,9),('Marseille','13055',13201,16)]:
    codes={str(start+i) for i in range(count)}
    districts=[row for row in communes if row[1] in codes]
    assert len(districts)==count and all(row[0].startswith(name+" ") for row in districts)
    communes=[row for row in communes if row[1] not in codes]+[[name,code,sum(row[2] for row in districts)]]
communes.sort(key=lambda row:row[1])
assert len(communes)>34000 and len({r[1] for r in communes})==len(communes)
assert ['Paris','75056',2103778] in communes
(out/'communes-2023.json.gz').write_bytes(gzip.compress(json.dumps(communes,ensure_ascii=False,separators=(',',':')).encode(),mtime=0))
(out/'source.json').write_text(json.dumps(dict(publisher='Insee',year=2023,measure='population municipale',scope='France hors Mayotte',communes=len(communes),url='https://www.insee.fr/fr/statistiques/8680726',zip_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),license="Etalab Open Licence 2.0",license_url="https://www.insee.fr/en/information/2409130"),indent=2)+'\n')
