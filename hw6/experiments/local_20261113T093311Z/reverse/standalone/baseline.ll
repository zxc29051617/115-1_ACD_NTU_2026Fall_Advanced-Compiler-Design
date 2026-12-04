; ModuleID = '/work/tests/kernel_reverse.ll'
source_filename = "/work/tests/kernel_reverse.ll"

define i64 @kernel(ptr %p, ptr %q, ptr %choices, i64 %n) {
entry:
  %last = sub i64 %n, 1
  %empty = icmp eq i64 %n, 0
  br i1 %empty, label %exit, label %loop

loop:                                             ; preds = %join, %entry
  %index = phi i64 [ 0, %entry ], [ %next, %join ]
  %sum = phi i64 [ 0, %entry ], [ %updated, %join ]
  %cp = getelementptr i8, ptr %choices, i64 %index
  %choice = load i8, ptr %cp, align 1
  %reverse = sub i64 %last, %index
  %condition = icmp ne i8 %choice, 0
  br i1 %condition, label %left, label %right

left:                                             ; preds = %loop
  %lp = getelementptr i64, ptr %p, i64 %index
  %lv = load i64, ptr %lp, align 8
  %l = mul i64 %lv, 3
  br label %join

right:                                            ; preds = %loop
  %rp = getelementptr i64, ptr %q, i64 %reverse
  %rv = load i64, ptr %rp, align 8
  %r = mul i64 %rv, 5
  br label %join

join:                                             ; preds = %right, %left
  %value = phi i64 [ %l, %left ], [ %r, %right ]
  %updated = add i64 %sum, %value
  %next = add i64 %index, 1
  %done = icmp eq i64 %next, %n
  br i1 %done, label %exit, label %loop

exit:                                             ; preds = %join, %entry
  %result = phi i64 [ 0, %entry ], [ %updated, %join ]
  ret i64 %result
}
