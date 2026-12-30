import importlib.util,sys,pathlib
base=pathlib.Path('reader').resolve()
sys.path.insert(0,str(base/'scripts'))
spec=importlib.util.spec_from_file_location('private_mobile_exporter',base/'scripts/export_book_mobile_layout.py')
e=importlib.util.module_from_spec(spec);spec.loader.exec_module(e)
e.CSS+='''
@page {size:100mm 178mm; margin:6mm 6mm 9mm; @bottom-center {font-size:8pt}}
body {font-size:11pt;line-height:1.5;overflow-wrap:anywhere} h1 {font-size:19pt} h2 {font-size:16pt} h3 {font-size:13pt}
img {max-width:100%; max-height:145mm} table {font-size:8pt; max-width:100%} table.wide {font-size:7pt;table-layout:fixed} table.extra-wide {font-size:6pt;table-layout:fixed;width:100%!important;height:auto!important;break-inside:avoid} table.extra-wide th,table.extra-wide td {padding:.5pt!important;overflow-wrap:anywhere;width:7.142857%!important;height:auto!important;box-sizing:border-box;text-align:center} table.extra-wide th:first-child,table.extra-wide td:first-child {width:7.142857%!important} table.extra-wide tr {height:auto!important}
th,td {padding:2pt;overflow-wrap:anywhere} bdi, bdi * {white-space:normal!important;overflow-wrap:anywhere!important} a, code, span {overflow-wrap:anywhere} .cover {padding-top:6mm} .path {font-size:7pt}
'''
# Keep verified input inventory exactly as it was used in the 04:00 review,
# excluding audit packaging artifacts; book content and annotations remain unchanged.
original_inventory=e.inventory
e.inventory=lambda:[p for p in original_inventory() if not p.relative_to(base).as_posix().startswith('review/') and p.name not in ('MANIFEST.sha256','README-review.he.txt','REVIEW-BUILD-AUDIT.json','export-manifest.json','build_private_site.py','export_book_mobile_layout.py')]
sys.argv=['export_book_private.py','--output',str(pathlib.Path('result').resolve())]
e.main()
