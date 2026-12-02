from bearing.recording_display import recording_fields


def test_conditions():
    for code, speed, torque, force in [('N15_M07_F10','1,500 RPM','0.7 Nm','1,000 N'),('N09_M07_F10','900 RPM','0.7 Nm','1,000 N'),('N15_M01_F10','1,500 RPM','0.1 Nm','1,000 N'),('N15_M07_F04','1,500 RPM','0.7 Nm','400 N')]:
        for specimen, truth, condition in [('K001',0,'Healthy'),('KA01',1,'Damaged')]:
            p=dict(operating_condition=code,source_file=f'{code}_{specimen}_3.mat',bearing_id=specimen,ground_truth=truth,samples=256000,effective_sample_rate_hz=64000)
            d=dict(recording_fields(p))
            assert (d['Rotational speed'],d['Load torque'],d['Radial force']) == (speed,torque,force)
            assert d['Known condition']==condition and d['Recording number']=='3'
            assert d['Effective sample rate']=='64.000 kHz'
            assert d['Damage location']==('None' if truth==0 else 'Outer')
