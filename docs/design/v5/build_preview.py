import pathlib,re,sys
d=pathlib.Path(__file__).parent
src=(d/'preview.src.html').read_text()
css=(d/'tokens.css').read_text()+'\n'+(d/'components.css').read_text()
logo=(d/'assets/logo/piste-lockup.svg').read_text()
ill=(d/'assets/illustrations/confidentialite.svg').read_text()
font='<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant:wght@300;400;500;600&display=swap">'
out=src.replace('/*CSS*/',css,1).replace('<!--LOGO-->',logo).replace('<!--ILLUS-->',ill).replace('<!--FONT-->',font)
(d/'preview.html').write_text(out)
print(len(out))
