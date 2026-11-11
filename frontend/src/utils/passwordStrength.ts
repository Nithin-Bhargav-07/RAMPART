/**
 * Client-side password strength assessment for RAMPART administrator setup.
 *
 * Evaluates length, character variety, and common password patterns locally.
 * NEVER transmits password data externally and NEVER logs credentials.
 */

export type PasswordStrengthLevel = 'weak' | 'fair' | 'good' | 'strong';

export interface PasswordStrengthResult {
  score: number; // 0 (empty) to 4 (strong)
  level: PasswordStrengthLevel;
  label: 'Weak' | 'Fair' | 'Good' | 'Strong' | '—';
  barColorClass: string;
  textColorClass: string;
  feedback: string;
}

const COMMON_PATTERNS = [
  'password',
  'passcode',
  'admin',
  'administrator',
  'root',
  'letmein',
  'welcome',
  'changeme',
  'rampart',
  'flagsmith',
  'prometheus',
  'default',
  'secret',
  'qwerty',
  'login',
  'operator',
  'access',
  'master',
];

const SEQUENCES = [
  '01234567890',
  '09876543210',
  'abcdefghijklmnopqrstuvwxyz',
  'zyxwvutsrqponmlkjihgfedcba',
  'qwertyuiop',
  'asdfghjkl',
  'zxcvbnm',
];

/**
 * Checks if a string contains consecutive sequential characters of length >= 4
 * from known keyboard or alphabetical/numerical sequences.
 */
function containsSequence(text: string): boolean {
  const lower = text.toLowerCase();
  for (const seq of SEQUENCES) {
    for (let i = 0; i <= seq.length - 4; i++) {
      const sub = seq.substring(i, i + 4);
      if (lower.includes(sub)) {
        return true;
      }
    }
  }
  return false;
}

/**
 * Checks for 3 or more consecutive identical characters (e.g. 'aaa', '111', '$$$').
 */
function containsRepeatedChars(text: string): boolean {
  return /(.)\1{2,}/.test(text);
}

/**
 * Evaluates password strength locally using pure client-side heuristic analysis.
 *
 * @param password The raw password string to evaluate.
 * @param username Optional username to detect credential reuse patterns.
 * @returns PasswordStrengthResult with 4-level classification and actionable feedback.
 */
export function evaluatePasswordStrength(
  password: string,
  username?: string
): PasswordStrengthResult {
  if (!password || password.length === 0) {
    return {
      score: 0,
      level: 'weak',
      label: '—',
      barColorClass: 'bg-stone-300 dark:bg-stone-700',
      textColorClass: 'text-stone-400 dark:text-stone-500',
      feedback: 'Minimum 8 characters with mixed letters, numbers, and symbols recommended.',
    };
  }

  const length = password.length;
  const lower = password.toLowerCase();

  // Character variety checks
  const hasLower = /[a-z]/.test(password);
  const hasUpper = /[A-Z]/.test(password);
  const hasDigit = /[0-9]/.test(password);
  const hasSymbol = /[^a-zA-Z0-9]/.test(password);

  const varietyCount =
    (hasLower ? 1 : 0) +
    (hasUpper ? 1 : 0) +
    (hasDigit ? 1 : 0) +
    (hasSymbol ? 1 : 0);

  // Pattern checks
  const trimmedUser = username?.trim().toLowerCase();
  const containsUsername =
    Boolean(trimmedUser && trimmedUser.length >= 3 && lower.includes(trimmedUser));

  const containsCommonWord = COMMON_PATTERNS.some((word) => lower.includes(word));
  const hasSequentialPattern = containsSequence(password);
  const hasRepeatedPattern = containsRepeatedChars(password);

  // Minimum length check (Backend requires min 8 characters)
  if (length < 8) {
    return {
      score: 1,
      level: 'weak',
      label: 'Weak',
      barColorClass: 'bg-status-critical',
      textColorClass: 'text-status-critical',
      feedback: `At least 8 characters required (${8 - length} more needed).`,
    };
  }

  // Predictable common patterns or credential reuse
  if (containsUsername) {
    return {
      score: 1,
      level: 'weak',
      label: 'Weak',
      barColorClass: 'bg-status-critical',
      textColorClass: 'text-status-critical',
      feedback: 'Password should not contain your admin username.',
    };
  }

  if (containsCommonWord) {
    return {
      score: 1,
      level: 'weak',
      label: 'Weak',
      barColorClass: 'bg-status-critical',
      textColorClass: 'text-status-critical',
      feedback: 'Avoid common words and dictionary terms. Use a unique passphrase.',
    };
  }

  if (hasSequentialPattern) {
    return {
      score: 1,
      level: 'weak',
      label: 'Weak',
      barColorClass: 'bg-status-critical',
      textColorClass: 'text-status-critical',
      feedback: 'Avoid sequential numbers or keyboard sequences (e.g. 1234, qwerty).',
    };
  }

  if (hasRepeatedPattern && varietyCount <= 2) {
    return {
      score: 1,
      level: 'weak',
      label: 'Weak',
      barColorClass: 'bg-status-critical',
      textColorClass: 'text-status-critical',
      feedback: 'Avoid repeated characters (e.g. aaa, 111). Add character variety.',
    };
  }

  // Level classification based on length and variety
  if (varietyCount <= 1) {
    return {
      score: 1,
      level: 'weak',
      label: 'Weak',
      barColorClass: 'bg-status-critical',
      textColorClass: 'text-status-critical',
      feedback: 'Add uppercase letters, numbers, or symbols to increase complexity.',
    };
  }

  if (varietyCount === 2) {
    if (length >= 14) {
      return {
        score: 3,
        level: 'good',
        label: 'Good',
        barColorClass: 'bg-[#477BC4] dark:bg-[#83A9E8]',
        textColorClass: 'text-[#477BC4] dark:text-[#83A9E8]',
        feedback: 'Good passphrase length. Add symbols or uppercase letters for stronger security.',
      };
    }
    return {
      score: 2,
      level: 'fair',
      label: 'Fair',
      barColorClass: 'bg-status-warning',
      textColorClass: 'text-status-warning',
      feedback: 'Acceptable length. Add numbers, symbols, or uppercase letters for better security.',
    };
  }

  if (varietyCount === 3) {
    if (length >= 12) {
      return {
        score: 4,
        level: 'strong',
        label: 'Strong',
        barColorClass: 'bg-status-healthy',
        textColorClass: 'text-status-healthy',
        feedback: 'Strong password meeting enterprise security standards.',
      };
    }
    return {
      score: 3,
      level: 'good',
      label: 'Good',
      barColorClass: 'bg-[#477BC4] dark:bg-[#83A9E8]',
      textColorClass: 'text-[#477BC4] dark:text-[#83A9E8]',
      feedback: 'Good mix. Increase length to 12+ characters for maximum security.',
    };
  }

  // varietyCount >= 4 (lower, upper, digit, symbol)
  if (length >= 10) {
    return {
      score: 4,
      level: 'strong',
      label: 'Strong',
      barColorClass: 'bg-status-healthy',
      textColorClass: 'text-status-healthy',
      feedback: 'Strong password with diverse character types.',
    };
  }

  return {
    score: 3,
    level: 'good',
    label: 'Good',
    barColorClass: 'bg-[#477BC4] dark:bg-[#83A9E8]',
    textColorClass: 'text-[#477BC4] dark:text-[#83A9E8]',
    feedback: 'Excellent character variety. Extend length to 10+ characters for maximum strength.',
  };
}
