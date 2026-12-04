	.text
	.file	"kernel.ll"
	.globl	kernel                          # -- Begin function kernel
	.p2align	4, 0x90
	.type	kernel,@function
kernel:                                 # @kernel
	.cfi_startproc
# %bb.0:                                # %entry
	testq	%rcx, %rcx
	je	.LBB0_1
# %bb.3:                                # %loop.preheader
	xorl	%r8d, %r8d
	xorl	%eax, %eax
	.p2align	4, 0x90
.LBB0_4:                                # %loop
                                        # =>This Inner Loop Header: Depth=1
	xorl	%r9d, %r9d
	cmpb	$0, (%rdx,%r8)
	movq	%rsi, %r10
	cmovneq	%rdi, %r10
	sete	%r9b
	leaq	3(,%r9,2), %r9
	imulq	(%r10,%r8,8), %r9
	addq	%r9, %rax
	incq	%r8
	cmpq	%r8, %rcx
	jne	.LBB0_4
# %bb.2:                                # %exit
	retq
.LBB0_1:
	xorl	%eax, %eax
	retq
.Lfunc_end0:
	.size	kernel, .Lfunc_end0-kernel
	.cfi_endproc
                                        # -- End function
	.section	".note.GNU-stack","",@progbits
	.addrsig
