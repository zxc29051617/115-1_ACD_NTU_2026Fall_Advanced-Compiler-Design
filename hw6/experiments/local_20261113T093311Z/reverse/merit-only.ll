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
  %merit.condition = freeze i1 %condition
  %merit.select = select i1 %merit.condition, ptr %p, ptr %q
  %merit.select1 = select i1 %merit.condition, i64 %index, i64 %reverse
  %merit.address = getelementptr i64, ptr %merit.select, i64 %merit.select1
  %merit.load = load i64, ptr %merit.address, align 8
  %merit.select2 = select i1 %merit.condition, i64 3, i64 5
  %merit.value = mul i64 %merit.load, %merit.select2
  br label %join

join:                                             ; preds = %loop
  %updated = add i64 %sum, %merit.value
  %next = add i64 %index, 1
  %done = icmp eq i64 %next, %n
  br i1 %done, label %exit, label %loop

exit:                                             ; preds = %join, %entry
  %result = phi i64 [ 0, %entry ], [ %updated, %join ]
  ret i64 %result
}
