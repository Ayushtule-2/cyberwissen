import { splitList } from "./api";
import type {
  AccessForm,
  ConsentForm,
  IdentityForm,
  ProfileForm,
} from "../types/onboarding";

export type Errors = Record<string, string>;

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MOBILE_RE = /^\d{8,15}$/; // digits only, matches backend
const COUNTRY_RE = /^[A-Z]{2}$/;
const ACCESS_CODE_RE = /^[A-Z0-9_]+$/;
const UNSAFE = /[<>{}[\]$;`]/;

const DOC_RE: Record<string, RegExp> = {
  PAN: /^[A-Z]{5}[0-9]{4}[A-Z]$/,
  AADHAAR: /^[0-9]{12}$/,
  PASSPORT: /^[A-Z0-9]{6,12}$/,
};

const DOC_HINT: Record<string, string> = {
  PAN: "PAN must look like ABCDE1234F.",
  AADHAAR: "Aadhaar must be 12 digits.",
  PASSPORT: "Passport must be 6–12 letters/numbers.",
};

export function validateProfile(form: ProfileForm): Errors {
  const errors: Errors = {};

  if (!form.first_name.trim()) errors.first_name = "First name is required.";
  else if (UNSAFE.test(form.first_name))
    errors.first_name = "First name contains invalid characters.";

  if (!form.last_name.trim()) errors.last_name = "Last name is required.";
  else if (UNSAFE.test(form.last_name))
    errors.last_name = "Last name contains invalid characters.";

  if (!form.email.trim()) errors.email = "Email is required.";
  else if (!EMAIL_RE.test(form.email)) errors.email = "Enter a valid email address.";

  if (!form.mobile_number.trim()) errors.mobile_number = "Mobile number is required.";
  else if (!MOBILE_RE.test(form.mobile_number.trim()))
    errors.mobile_number = "Enter digits only (8 to 15 digits).";

  const cc = form.country_code.trim().toUpperCase();
  if (!cc) errors.country_code = "Country code is required.";
  else if (!COUNTRY_RE.test(cc)) errors.country_code = "Use a 2-letter ISO code (e.g. IN).";

  return errors;
}

export function validateIdentity(form: IdentityForm): Errors {
  const errors: Errors = {};
  const value = form.document_number.trim().toUpperCase();
  const pattern = DOC_RE[form.document_type];

  if (!value) {
    errors.document_number = "Document number is required.";
  } else if (pattern && !pattern.test(value)) {
    errors.document_number =
      DOC_HINT[form.document_type] || `Enter a valid ${form.document_type} number.`;
  }

  return errors;
}

export function validateConsent(form: ConsentForm): Errors {
  const errors: Errors = {};
  if (!form.terms_accepted) errors.terms = "You must accept the terms and conditions.";
  if (!form.privacy_policy_accepted)
    errors.privacy = "You must accept the privacy policy.";
  return errors;
}

export function validateMfaDestination(method: string, destination: string): Errors {
  const errors: Errors = {};
  const value = destination.trim();

  if (!value) {
    errors.destination = "Destination is required.";
  } else if (method === "EMAIL" && !EMAIL_RE.test(value)) {
    errors.destination = "Enter a valid email address for email OTP.";
  } else if (method === "SMS" && !MOBILE_RE.test(value)) {
    errors.destination = "Enter a valid mobile number (8 to 15 digits) for SMS OTP.";
  }

  return errors;
}

export function validateAccess(form: AccessForm): Errors {
  const errors: Errors = {};

  if (!form.application_code.trim()) {
    errors.application_code = "Application code is required.";
  } else if (!ACCESS_CODE_RE.test(form.application_code.trim())) {
    errors.application_code = "Use uppercase letters, numbers, and underscores only.";
  }
  if (splitList(form.roles).length === 0) {
    errors.roles = "Add at least one role (comma-separated).";
  }
  if (splitList(form.scopes).length === 0) {
    errors.scopes = "Add at least one scope (comma-separated).";
  }

  return errors;
}
