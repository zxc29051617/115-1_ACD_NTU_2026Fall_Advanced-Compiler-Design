	.text
	.file	"kernel_reverse.ll"
	.globl	kernel                          # -- Begin function kernel
	.p2align	4, 0x90
	.type	kernel,@function
kernel:                                 # @kernel
	.cfi_startproc
# %bb.0:                                # %entry
	subq	$1, %rcx
	jae	.LBB0_3
# %bb.1:
	xorl	%eax, %eax
	retq
.LBB0_3:                                # %loop.preheader
	xorl	%r8d, %r8d
	xorl	%eax, %eax
	.p2align	4, 0x90
.LBB0_4:                                # %loop
                                        # =>This Inner Loop Header: Depth=1
	xorl	%r9d, %r9d
	cmpb	$0, (%rdx,%r8)
	movq	%rsi, %r10
	cmovneq	%rdi, %r10
	movq	%rcx, %r11
	cmovneq	%r8, %r11
	sete	%r9b
	leaq	3(,%r9,2), %r9
	imulq	(%r10,%r11,8), %r9
	addq	%r9, %rax
	incq	%r8
	addq	$-1, %rcx
	jb	.LBB0_4
# %bb.2:                                # %exit
	retq
.Lfunc_end0:
	.size	kernel, .Lfunc_end0-kernel
	.cfi_endproc
                                        # -- End function
	.section	".note.GNU-stack","",@progbits
	.addrsig
