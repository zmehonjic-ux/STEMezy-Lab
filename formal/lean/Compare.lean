import Quadratics

-- Input format
private def classify (line : String) : Option String := do
  let nums ← (line.trim.splitOn " ").mapM String.toInt?
  let a :: b :: c :: w :: n :: d :: rest := nums | none
  guard (a != 0 && w*w == b*b - 4*a*c && d > 0)
  let y ← match rest with
    | [] => some none
    | [m, e] => if e > 0 then some (some ((m : ℚ) / e)) else none
    | _ => none
  let r : ℚ := ((-b-w : Int) : ℚ) / (2*a)
  let s : ℚ := ((-b+w : Int) : ℚ) / (2*a)
  return match STEMezy.grade r s ((n : ℚ) / d) y with
    | .correct => "correct"
    | .missing => "missing"
    | .wrong => "wrong"
    | .duplicate => "duplicate"

def main : IO Unit := do
  let input ← IO.getStdin
  repeat
    let line ← input.getLine
    if line.isEmpty then break
    let some result := classify line | throw (IO.userError "invalid test vector")
    IO.println result
