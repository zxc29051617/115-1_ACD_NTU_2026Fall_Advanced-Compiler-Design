; ModuleID = '/work/tests/kernel.ll'
source_filename = "/work/tests/kernel.ll"

; Function Attrs: nofree norecurse nosync nounwind memory(read, inaccessiblemem: none)
define i64 @kernel(ptr nocapture readonly %p, ptr nocapture readonly %q, ptr nocapture readonly %choices, i64 %n) local_unnamed_addr #0 {
entry:
  %empty = icmp eq i64 %n, 0
  br i1 %empty, label %exit, label %loop

loop:                                             ; preds = %entry, %loop
  %index = phi i64 [ %next, %loop ], [ 0, %entry ]
  %sum = phi i64 [ %updated, %loop ], [ 0, %entry ]
  %cp = getelementptr i8, ptr %choices, i64 %index
  %choice = load i8, ptr %cp, align 1
  %condition.not = icmp eq i8 %choice, 0
  %q.p = select i1 %condition.not, ptr %q, ptr %p
  %. = select i1 %condition.not, i64 5, i64 3
  %rp = getelementptr i64, ptr %q.p, i64 %index
  %rv = load i64, ptr %rp, align 8
  %r = mul i64 %rv, %.
  %updated = add i64 %r, %sum
  %next = add nuw i64 %index, 1
  %done = icmp eq i64 %next, %n
  br i1 %done, label %exit, label %loop

exit:                                             ; preds = %loop, %entry
  %result = phi i64 [ 0, %entry ], [ %updated, %loop ]
  ret i64 %result
}

attributes #0 = { nofree norecurse nosync nounwind memory(read, inaccessiblemem: none) }
