def conv_width(width, kernel, padding, stride):
    return (width + 2*padding-kernel)//stride+1
