import Mathlib.Algebra.QuadraticDiscriminant
import Mathlib.Tactic.Ring
import Mathlib.Data.Rat.Defs

/-! Quadratics -/
namespace STEMezy

section Algebra
variable {K : Type*} [Field K]

def poly (a b c x : K) := a * (x * x) + b * x + c

/-- Coefficients -/
theorem expand_factors (p q r s x : K) :
    poly (q*s) (-(q*r + s*p)) (p*r) x = (q*x - p) * (s*x - r) := by
  unfold poly
  ring

theorem generated_roots (p q r s x : K) (hq : q ≠ 0) (hs : s ≠ 0) :
    poly (q*s) (-(q*r + s*p)) (p*r) x = 0 ↔ x = p/q ∨ x = r/s := by
  rw [expand_factors, mul_eq_zero, sub_eq_zero, sub_eq_zero, eq_div_iff hq,
    eq_div_iff hs, mul_comm q x, mul_comm s x]

theorem square_discriminant (p q r s : K) :
    discrim (q*s) (-(q*r + s*p)) (p*r) = (q*r - s*p)^2 := by
  unfold discrim
  ring

theorem repeated_iff (p q r s : K) (hq : q ≠ 0) (hs : s ≠ 0) :
    discrim (q*s) (-(q*r + s*p)) (p*r) = 0 ↔ p/q = r/s := by
  rw [square_discriminant, sq_eq_zero_iff, sub_eq_zero, div_eq_div_iff hq hs,
    mul_comm q r, mul_comm s p, eq_comm]

/-- Zero root -/
theorem factor_out_x (a b x : K) :
    poly a b 0 x = 0 ↔ x = 0 ∨ a*x + b = 0 := by
  have h : poly a b 0 x = x * (a*x + b) := by unfold poly; ring
  rw [h, mul_eq_zero]

theorem cancellation_loses_zero (a b : K) (hb : b ≠ 0) :
    poly a b 0 0 = 0 ∧ a*0 + b ≠ 0 := by simp [poly, hb]

/-- Domain restriction -/
theorem cancel_with_domain (u v d : K) :
    (d ≠ 0 ∧ (u*d)/d = v) ↔ d ≠ 0 ∧ u = v := by
  by_cases h : d = 0
  · simp [h]
  · simp [h]

end Algebra

inductive Feedback where
  | correct | missing | duplicate | wrong
  deriving DecidableEq, Repr

/-- Root multiplicity -/
def grade {K : Type*} [DecidableEq K] (r s x : K) : Option K → Feedback
  | none => if x = r ∧ x = s then .correct
            else if x = r ∨ x = s then .missing else .wrong
  | some y => if x = y then .duplicate
              else if (x = r ∧ y = s) ∨ (x = s ∧ y = r) then .correct else .wrong

section Grading
variable {K : Type*} [DecidableEq K]

theorem duplicate_first (r s x : K) : grade r s x (some x) = .duplicate := by
  simp [grade]

theorem missing_iff (r s x : K) :
    grade r s x none = .missing ↔ (x = r ∨ x = s) ∧ r ≠ s := by
  by_cases h : r = s
  · subst s
    by_cases e : x = r <;> simp [grade, e]
  · have hn : ¬ (x = r ∧ x = s) := fun e => h (e.1.symm.trans e.2)
    by_cases e : x = r <;> simp_all [grade]

theorem single_correct (r s x : K) :
    grade r s x none = .correct ↔ x = r ∧ x = s := by
  simp only [grade]
  split
  · next h => exact iff_of_true rfl h
  · next h => split <;> simp [h]

theorem pair_correct (r s x y : K) :
    grade r s x (some y) = .correct ↔
      x ≠ y ∧ ∀ z, (z = x ∨ z = y) ↔ (z = r ∨ z = s) := by
  by_cases h : x = y
  · simp [grade, h]
  simp only [grade, if_neg h, Ne, h, if_false, not_false_eq_true, true_and]
  constructor
  · split
    · next e =>
        rcases e with ⟨rfl, rfl⟩ | ⟨rfl, rfl⟩
        · simp
        · simp [or_comm]
    · simp
  · intro all
    have hx := (all x).mp (Or.inl rfl)
    have hy := (all y).mp (Or.inr rfl)
    have pair : (x = r ∧ y = s) ∨ (x = s ∧ y = r) := by
      rcases hx with hr | hs <;> rcases hy with kr | ks
      · exact (h (hr.trans kr.symm)).elim
      · exact Or.inl ⟨hr, ks⟩
      · exact Or.inr ⟨hs, kr⟩
      · exact (h (hs.trans ks.symm)).elim
    rw [if_pos pair]

variable [Field K] [NeZero (2 : K)]

/-- Two roots -/
theorem formula_pair (a b c w x y : K) (ha : a ≠ 0) (hw : discrim a b c = w*w) :
    grade ((-b-w)/(2*a)) ((-b+w)/(2*a)) x (some y) = .correct ↔
      x ≠ y ∧ ∀ z, (z = x ∨ z = y) ↔ poly a b c z = 0 := by
  rw [pair_correct]
  simp only [poly, quadratic_eq_zero_iff ha hw, or_comm]

/-- Single root -/
theorem formula_single (a b c w x : K) (ha : a ≠ 0) (hw : discrim a b c = w*w) :
    grade ((-b-w)/(2*a)) ((-b+w)/(2*a)) x none = .correct ↔
      ∀ z, z = x ↔ poly a b c z = 0 := by
  rw [single_correct]
  simp only [poly, quadratic_eq_zero_iff ha hw]
  constructor
  · rintro ⟨h₁, h₂⟩ z
    rw [← h₁, ← h₂, or_self]
  · intro all
    exact ⟨((all _).mpr (Or.inr rfl)).symm, ((all _).mpr (Or.inl rfl)).symm⟩

end Grading

-- Examples
example : grade (-6 : ℚ) (3/2) (-6) none = .missing := by norm_num [grade]
example : grade (-6 : ℚ) (3/2) (3/2) (some (15/10)) = .duplicate := by norm_num [grade]
example : grade (-6 : ℚ) (3/2) (3/2) (some (-6)) = .correct := by norm_num [grade]
example : grade (2 : ℚ) 2 2 none = .correct := by norm_num [grade]
example : grade (2 : ℚ) 2 2 (some 2) = .duplicate := by norm_num [grade]

end STEMezy
