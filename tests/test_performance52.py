from bearing import performance as p

def test_sources():
    e={'rows':[{'metadata':{'mode':'Recorded','execution':'Python only','recording':{'bearing_id':'KA04','source_file':'a.mat'},'recording_fields':[('Known condition','Damaged')],'topology':[8,4,2]}}]}
    source,items=p.configuration_summary('EXP-001',e)
    assert 'main workspace' in source and dict(items)['Bearing']=='KA04'
    source,items=p.configuration_summary('Imported',{'rows':[{'metadata':{'legacy_context':{'mode':'Recorded'}}}]},'test.zip')
    assert 'test.zip' in source and 'Input mode' not in dict(items)
    assert len(p.DEFINITIONS)==len(p.METRICS)==26
