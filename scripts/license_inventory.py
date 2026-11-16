"""Print installed Python package license metadata; not a complete SBOM."""
import importlib.metadata as metadata,json
rows=[]
for package in metadata.distributions():
 m=package.metadata
 rows.append({'name':m.get('Name'),'version':package.version,'license':m.get('License-Expression') or m.get('License'),'homepage':m.get('Home-page'),'classifiers':[x for x in m.get_all('Classifier',[]) if x.startswith('License ::')]})
print(json.dumps(sorted(rows,key=lambda x:(x['name'] or '').lower()),indent=2))
