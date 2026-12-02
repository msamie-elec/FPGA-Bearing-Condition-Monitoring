"""Export exactly what the GUI plots; no model training or fabricated FPGA waveforms."""
import csv
import io
import json
import zipfile
from pathlib import Path


def _csv(headers,rows):
    stream=io.StringIO(newline='');writer=csv.writer(stream);writer.writerow(headers);writer.writerows(rows)
    return stream.getvalue()


def export_plots(path,analysis,feature_history,pairs,feature_names,metadata=None):
    """Write raw host waves + FFT + host feature histories + paired output scores.

    `analysis` can be None in manual-feature mode. In that case there are no
    raw host waves to export. FPGA data contain output scores, not sensor waves.
    """
    output=Path(path);output.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        if analysis is not None:
            rows=zip(analysis.time,analysis.vibration,analysis.current)
            archive.writestr('host_signal_samples.csv',_csv(['time_s','host_vibration','host_motor_current'],rows))
            rows=zip(analysis.frequency_hz,analysis.vibration_amplitude,analysis.current_amplitude)
            archive.writestr('host_fft.csv',_csv(['frequency_hz','host_vibration_amplitude','host_current_amplitude'],rows))
        archive.writestr('host_feature_history.csv',_csv(['window',*feature_names],((j+1,*row) for j,row in enumerate(feature_history))))
        archive.writestr('sim_imp_score_history.csv',_csv(
            ['window','elapsed_s','python_score_healthy','python_score_damaged','fpga_score_healthy','fpga_score_damaged','fpga_cycles','exact_match'],
            ((j+1,row.get('elapsed'),*row['reference'],*(row['fpga'] if row['fpga'] is not None else ('','')),row.get('cycles'),row.get('match')) for j,row in enumerate(pairs))
        ))
        manifest={'kind':'GUI plot export (not a trained model or physical diagnosis)',
                  'signal_sources':'Host measurement or virtual stimulus only; the FPGA does not produce vibration/current waveforms',
                  'score_sources':'SIM=Python integer reference; IMP=physical FPGA UART response when available',
                  'model_quality':'Model not independently accepted as an industrial bearing classifier',
                  **(metadata or {})}
        archive.writestr('README.json',json.dumps(manifest,indent=2))
    return output
