(define (problem trip) (:domain cave)
 (:init (in r3) (count n1) (= (total-cost) 0) (succ n0 n1) (succ n1 n2) (succ n2 n3) (succ n3 n4) (succ n4 n5) (succ n5 n6) (succ n6 n7) (carried lamp) (free emerald) (at emerald r100) (free vase) (at vase r97) (free pillow) (at pillow r96) (free silver) (at silver r28) (free pyramid) (at pyramid r101))
 (:goal (and (in r3) (carried lamp) (at emerald r3) (at vase r3) (at pillow r3) (at silver r3) (at pyramid r3)))
 (:metric minimize (total-cost)))
