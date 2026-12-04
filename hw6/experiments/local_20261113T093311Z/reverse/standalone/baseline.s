	.text
	.file	"kernel_reverse.ll"
	.globl	kernel                          # -- Begin function kernel
	.p2align	4, 0x90
	.type	kernel,@function
kernel:                                 # @kernel
	.cfi_startproc
# %bb.0:                                # %entry
	testq	%rcx, %rcx
	je	.LBB0_1
# %bb.3:                                # %loop.preheader
	leaq	(%rsi,%rcx,8), %rsi
	addq	$-8, %rsi
	xorl	%r8d, %r8d
	xorl	%eax, %eax
	jmp	.LBB0_4
	.p2align	4, 0x90
.LBB0_6:                                # %right
                                        #   in Loop: Header=BB0_4 Depth=1
	movq	(%rsi), %r9
	leaq	(%r9,%r9,4), %r9
.LBB0_7:                                # %join
                                        #   in Loop: Header=BB0_4 Depth=1
	addq	%r9, %rax
	incq	%r8
	addq	$-8, %rsi
	cmpq	%r8, %rcx
	je	.LBB0_2
.LBB0_4:                                # %loop
                                        # =>This Inner Loop Header: Depth=1
	cmpb	$0, (%rdx,%r8)
	je	.LBB0_6
# %bb.5:                                # %left
                                        #   in Loop: Header=BB0_4 Depth=1
	movq	(%rdi,%r8,8), %r9
	leaq	(%r9,%r9,2), %r9
	jmp	.LBB0_7
.LBB0_1:
	xorl	%eax, %eax
.LBB0_2:                                # %exit
	retq
.Lfunc_end0:
	.size	kernel, .Lfunc_end0-kernel
	.cfi_endproc
                                        # -- End function
	.section	".note.GNU-stack","",@progbits
	.addrsig
