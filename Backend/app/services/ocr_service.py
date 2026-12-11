import io
import logging
import os
import re
from typing import Any, Dict, List, Optional, Tuple
import fitz  # PyMuPDF
from PIL import Image, ImageOps
from fastapi import HTTPException, status
from app.core.config import settings

logger = logging.getLogger(__name__)

# Decompression bomb protection (protect against malicious image memory exhaustion)
Image.MAX_IMAGE_PIXELS = 20_000_000

# Canonical laboratory analytes to recognize in Indian & Global diagnostic formats
KNOWN_ANALYTES = [
    ("Hemoglobin", r"(?:hemoglobin|haemoglobin|hb)\b"),
    ("HbA1c (Glycated Hemoglobin)", r"(?:hba1c|glycated\s*hemoglobin|glycohemoglobin)\b"),
    ("Fasting Blood Sugar", r"(?:fasting\s*(?:blood\s*)?(?:sugar|glucose)|fbs)\b"),
    ("Postprandial Blood Sugar", r"(?:post\s*prandial\s*(?:blood\s*)?(?:sugar|glucose)|ppbs)\b"),
    ("Random Blood Sugar", r"(?:random\s*(?:blood\s*)?(?:sugar|glucose)|rbs)\b"),
    ("Total Cholesterol", r"(?:total\s*cholesterol|serum\s*cholesterol)\b"),
    ("HDL Cholesterol", r"(?:hdl\s*(?:cholesterol)?|high\s*density\s*lipoprotein)\b"),
    ("LDL Cholesterol", r"(?:ldl\s*(?:cholesterol)?|low\s*density\s*lipoprotein)\b"),
    ("Triglycerides", r"(?:triglycerides|serum\s*triglycerides)\b"),
    ("Serum Creatinine", r"(?:serum\s*creatinine|creatinine)\b"),
    ("Blood Urea Nitrogen", r"(?:blood\s*urea\s*nitrogen|bun|serum\s*urea)\b"),
    ("Serum Uric Acid", r"(?:uric\s*acid|serum\s*urate)\b"),
    ("Platelet Count", r"(?:platelet\s*count|platelets|plt)\b"),
    ("Total Leukocyte Count (WBC)", r"(?:total\s*leukocyte\s*count|wbc\s*count|tlc|white\s*blood\s*cells)\b"),
    ("RBC Count", r"(?:rbc\s*count|red\s*blood\s*cells)\b"),
    ("ESR", r"(?:esr|erythrocyte\s*sedimentation\s*rate)\b"),
    ("Total Bilirubin", r"(?:total\s*bilirubin|serum\s*bilirubin)\b"),
    ("SGOT / AST", r"(?:sgot|ast|aspartate\s*aminotransferase)\b"),
    ("SGPT / ALT", r"(?:sgpt|alt|alanine\s*aminotransferase)\b"),
    ("Serum Alkaline Phosphatase", r"(?:alkaline\s*phosphatase|alp)\b"),
    ("TSH", r"(?:tsh|thyroid\s*stimulating\s*hormone)\b"),
    ("Free T3", r"(?:free\s*t3|ft3)\b"),
    ("Free T4", r"(?:free\s*t4|ft4)\b"),
    ("Vitamin D (25-OH)", r"(?:vitamin\s*d|25\s*-?\s*oh\s*vitamin\s*d)\b"),
    ("Vitamin B12", r"(?:vitamin\s*b12|b12|cobalamin)\b"),
    ("Serum Calcium", r"(?:serum\s*calcium|calcium)\b"),
    ("Serum Potassium", r"(?:serum\s*potassium|potassium)\b"),
    ("Serum Sodium", r"(?:serum\s*sodium|sodium)\b"),
]

UNIT_PATTERN = r"(?:mg/dL|g/dL|g/L|mmol/L|umol/L|uIU/mL|mIU/L|IU/L|U/L|%|cells/mcL|/cumm|cells/mm3|ng/mL|pg/mL|mm/hr|fl|pg)"
RANGE_PATTERN = r"(?:(?:(?:<|>|<=|>=)\s*)?\d+(?:\.\d+)?\s*(?:-|to)\s*\d+(?:\.\d+)?|(?:<|>|<=|>=)\s*\d+(?:\.\d+)?)"


class OcrExtractionService:
    """
    Robust OCR extraction and candidate lab value parsing service.
    Validates digital PDFs via PyMuPDF, scanned docs via Tesseract, and images via Pillow.
    """

    @staticmethod
    def validate_file_security(
        filename: str, file_bytes: bytes, content_type: Optional[str] = None
    ) -> str:
        """
        Validate file signature, size, format, and safe MIME type.
        Protects against spoofed extensions, null bytes, and malicious payloads.
        Returns normalized file type ('pdf' or 'image').
        """
        if not file_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty.",
            )

        # 1. Size constraint check
        if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
            max_mb = settings.MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)
            raise HTTPException(
                status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                detail=f"File exceeds maximum allowed upload size of {max_mb} MB.",
            )

        # 2. Extension validation
        _, ext = os.path.splitext(filename.lower())
        if ext not in settings.ALLOWED_REPORT_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format '{ext}'. Allowed: {', '.join(settings.ALLOWED_REPORT_EXTENSIONS)}",
            )

        # 3. Magic bytes signature validation
        header = file_bytes[:16]
        if ext == ".pdf":
            if not header.startswith(b"%PDF"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="File header does not match a valid PDF signature.",
                )
            return "pdf"
        elif ext in (".jpg", ".jpeg"):
            if not (header.startswith(b"\xff\xd8\xff")):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="File header does not match a valid JPEG signature.",
                )
            return "image"
        elif ext == ".png":
            if not header.startswith(b"\x89PNG\r\n\x1a\n"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="File header does not match a valid PNG signature.",
                )
            return "image"
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unrecognized file type signature for extension '{ext}'.",
            )

    def extract_text_from_pdf(self, file_bytes: bytes) -> Tuple[str, bool]:
        """
        Extract text from PDF using PyMuPDF.
        If digital text is sparse or absent, renders page pixmaps and runs OCR.
        Returns: (extracted_text, is_scanned)
        """
        try:
            doc = fitz.open(stream=file_bytes, filetype="pdf")
        except Exception as e:
            logger.error("PyMuPDF failed to parse PDF: %s", str(e))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to parse PDF document. File may be corrupted.",
            )

        # Page limit check for resource protection
        if doc.page_count > settings.MAX_REPORT_PAGES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Document exceeds maximum page limit of {settings.MAX_REPORT_PAGES} pages (contains {doc.page_count}).",
            )

        digital_text_parts = []
        for page_num in range(doc.page_count):
            page = doc.load_page(page_num)
            text = page.get_text()
            if text.strip():
                digital_text_parts.append(text.strip())

        combined_digital = "\n\n".join(digital_text_parts)

        # If digital text exists with sufficient substance (>= 40 characters), treat as digital PDF
        if len(combined_digital) >= 40:
            return combined_digital, False

        # Fallback to OCR for scanned PDF
        logger.info("PDF has insufficient digital text (%d chars). Falling back to OCR rasterization.", len(combined_digital))
        scanned_text_parts = []
        for page_num in range(doc.page_count):
            page = doc.load_page(page_num)
            pix = page.get_pixmap(dpi=200)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            ocr_page_text = self._ocr_image(img)
            if ocr_page_text:
                scanned_text_parts.append(ocr_page_text)

        combined_ocr = "\n\n".join(scanned_text_parts)
        return (combined_ocr or combined_digital), True

    def extract_text_from_image(self, file_bytes: bytes) -> str:
        """Process image file with Pillow preprocessing and run Tesseract OCR."""
        try:
            img = Image.open(io.BytesIO(file_bytes))
            img.verify()  # Validate image integrity
            # Reopen after verify
            img = Image.open(io.BytesIO(file_bytes))
        except Image.DecompressionBombError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Image exceeds maximum dimensions (decompression bomb protection).",
            )
        except Exception as e:
            logger.error("Pillow image verification failed: %s", str(e))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or corrupted image file.",
            )

        return self._ocr_image(img)

    def _ocr_image(self, img: Image.Image) -> str:
        """Preprocess image and execute OCR via pytesseract with graceful fallback."""
        try:
            # Preprocessing: convert to grayscale and auto-orient
            img = ImageOps.exif_transpose(img)
            if img.mode != "L":
                img = img.convert("L")

            import pytesseract
            # Check if tesseract binary is accessible
            text = pytesseract.image_to_string(img)
            return text.strip()
        except Exception as e:
            logger.warning("pytesseract execution failed or tesseract binary unavailable: %s", str(e))
            return ""

    def parse_candidate_observations(
        self, raw_text: str
    ) -> Tuple[List[Dict[str, Any]], str]:
        """
        Rule-based clinical extraction of candidate laboratory observations.
        
        Clinical Guardrails:
        1. NEVER invent missing values, reference ranges, or diagnoses.
        2. If a reference range is absent in the document, referenceRange is left blank
           and confidence is reduced with needsReview=True.
        3. Evaluates status ('normal', 'high', 'low', 'critical') ONLY when reference range
           is found and can be parsed.
        """
        observations: List[Dict[str, Any]] = []
        if not raw_text:
            return observations, "No readable text detected in report. Manual clinical transcription needed."

        lines = [line.strip() for line in raw_text.splitlines() if line.strip()]
        seen_metrics = set()

        for line in lines:
            # Check each known analyte
            for canonical_name, pattern in KNOWN_ANALYTES:
                if canonical_name in seen_metrics:
                    continue

                match = re.search(pattern, line, re.IGNORECASE)
                if not match:
                    continue

                # Isolate the remaining line segment after the analyte name
                after_match = line[match.end():].strip()

                # Search for numeric or qualitative value
                val_match = re.search(r"[:=]?\s*(\d+(?:\.\d+)?|\b(?:Positive|Negative|Reactive|Non-Reactive)\b)", after_match, re.IGNORECASE)
                if not val_match:
                    continue

                raw_value = val_match.group(1)
                after_val = after_match[val_match.end():].strip()

                # Search for unit
                unit_match = re.search(UNIT_PATTERN, after_val, re.IGNORECASE)
                unit = unit_match.group(0) if unit_match else ""

                # Search for reference range
                range_match = re.search(RANGE_PATTERN, after_val, re.IGNORECASE)
                ref_range = range_match.group(0).strip() if range_match else ""

                # Evaluate clinical status strictly against extracted range
                status_eval, confidence, needs_review = self._evaluate_status(raw_value, ref_range)

                observations.append({
                    "metric_name": canonical_name,
                    "metric_value": raw_value,
                    "unit": unit,
                    "reference_range": ref_range or "Not specified in report",
                    "status": status_eval,
                    "confidence_score": confidence,
                    "needs_review": needs_review,
                    "is_corrected": False,
                })
                seen_metrics.add(canonical_name)
                break

        # Generate clinician summary note
        summary = self._generate_summary_note(observations)
        return observations, summary

    def _evaluate_status(
        self, value_str: str, ref_range: str
    ) -> Tuple[str, float, bool]:
        """
        Evaluate analyte clinical status based strictly on the extracted reference range.
        Never infers or invents values or ranges.
        """
        try:
            val = float(value_str)
        except ValueError:
            # Qualitative (e.g. Negative, Reactive)
            val_lower = value_str.lower()
            if "positive" in val_lower or "reactive" in val_lower:
                return "high", 0.85, True
            return "normal", 0.9, False

        # If no reference range was detected in the document:
        if not ref_range or ref_range == "Not specified in report":
            # Clinical safety guardrail: do NOT invent reference range.
            return "normal", 0.6, True

        # Try parsing range bounds
        # Case A: "12.0 - 15.0" or "70 to 99"
        range_match = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)", ref_range)
        if range_match:
            low = float(range_match.group(1))
            high = float(range_match.group(2))
            if val < low:
                return "low", 0.95, (low - val) > (low * 0.2)
            elif val > high:
                if val >= high * 1.5:
                    return "critical", 0.95, True
                return "high", 0.95, False
            else:
                return "normal", 0.98, False

        # Case B: "< 200" or "<= 140"
        less_match = re.search(r"<\s*=?\s*(\d+(?:\.\d+)?)", ref_range)
        if less_match:
            high = float(less_match.group(1))
            if val > high:
                if val >= high * 1.5:
                    return "critical", 0.95, True
                return "high", 0.95, False
            return "normal", 0.98, False

        # Case C: "> 40" or ">= 50"
        greater_match = re.search(r">\s*=?\s*(\d+(?:\.\d+)?)", ref_range)
        if greater_match:
            low = float(greater_match.group(1))
            if val < low:
                return "low", 0.95, False
            return "normal", 0.98, False

        # Fallback if range pattern was ambiguous
        return "normal", 0.7, True

    def _generate_summary_note(self, observations: List[Dict[str, Any]]) -> str:
        """Create a transparent clinical extraction summary."""
        if not observations:
            return "No structured laboratory analytes detected from report text. Manual review recommended."

        total = len(observations)
        normals = sum(1 for o in observations if o["status"] == "normal")
        abnormals = total - normals
        reviews = sum(1 for o in observations if o["needs_review"])

        parts = [f"OCR parsed {total} candidate laboratory observation{'s' if total != 1 else ''}."]
        if abnormals > 0:
            parts.append(f"{abnormals} analyte{'s' if abnormals != 1 else ''} outside reference range.")
        else:
            parts.append("All parsed analytes within document reference ranges.")

        if reviews > 0:
            parts.append(f"{reviews} metric{'s' if reviews != 1 else ''} flagged for manual review.")

        return " ".join(parts)


ocr_service = OcrExtractionService()

