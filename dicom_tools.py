"""Read-only exploration of DICOM SR measurements; not validated for Xeleris."""
from pathlib import Path

def inspect_dicom(path):
    try:import pydicom
    except ImportError as exc:raise RuntimeError('Install pydicom: python -m pip install pydicom') from exc
    ds=pydicom.dcmread(str(path),stop_before_pixels=True,force=False)
    meta={k:str(getattr(ds,k,'')) for k in ('Modality','SOPClassUID','StudyDate','SeriesDescription','PatientID','StudyInstanceUID')}
    candidates=[]
    def walk(dataset,depth=0):
        if depth>12 or len(candidates)>250:return
        seq=getattr(dataset,'ContentSequence',[])
        for item in seq:
            kind=str(getattr(item,'ValueType',''))
            if kind=='NUM' and hasattr(item,'MeasuredValueSequence'):
                try:
                    value=item.MeasuredValueSequence[0].NumericValue
                    units=item.MeasuredValueSequence[0].MeasurementUnitsCodeSequence[0]
                    unit=str(getattr(units,'CodeMeaning','') or getattr(units,'CodeValue',''))
                    name=item.ConceptNameCodeSequence[0]
                    label=str(getattr(name,'CodeMeaning','') or getattr(name,'CodeValue',''))
                    candidates.append({'label':label,'value':str(value),'unit':unit,'depth':depth})
                except (IndexError,AttributeError,TypeError):pass
            walk(item,depth+1)
    walk(ds)
    return meta,candidates


def render_frame(path, frame=0, center=None, width=None):
    """8-bit preview PNG; preserves aspect ratio, handles modality/VOI and color.

    Not a diagnostic workstation. Pixel spacing, overlays and fusion are not rendered.
    """
    import io
    import numpy as np
    import pydicom
    from pydicom.pixels import pixel_array, apply_modality_lut, apply_voi_lut
    from PIL import Image
    ds = pydicom.dcmread(str(path), stop_before_pixels=True)
    frames = int(getattr(ds, 'NumberOfFrames', 1))
    if not 0 <= int(frame) < frames: raise ValueError('Frame is out of range')
    if int(ds.Rows) * int(ds.Columns) > 32_000_000: raise ValueError('Image too large for preview')
    a = pixel_array(str(path), index=int(frame))
    if int(getattr(ds, 'SamplesPerPixel', 1)) == 1:
        a = apply_modality_lut(a, ds).astype(float)
        if (width is None) != (center is None): raise ValueError('Supply both window center and width')
        if width is not None:
            if float(width) <= 0: raise ValueError('Window width must be positive')
            lo, hi = float(center)-float(width)/2, float(center)+float(width)/2
            a = np.clip((a-lo)/(hi-lo), 0, 1)
        else:
            a = apply_voi_lut(a, ds).astype(float)
            lo, hi = np.nanmin(a), np.nanmax(a)
            a = (a-lo)/(hi-lo) if hi > lo else np.zeros_like(a)
        a = (np.nan_to_num(a)*255).clip(0,255).astype('uint8')
        if str(ds.PhotometricInterpretation) == 'MONOCHROME1': a = 255-a
    elif a.dtype != np.uint8:
        raise ValueError('Only 8-bit RGB/YBR color previews are supported')
    im = Image.fromarray(a)
    im.thumbnail((1600,1600))
    out = io.BytesIO(); im.save(out, format='PNG')
    return out.getvalue(), frames
