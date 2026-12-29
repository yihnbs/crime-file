// 병실 새 그림 시안. 주소에 ?art=a (3D 를 도트답게) · ?art=b (2D 를 새로 그림) 를 붙이면 그 시안으로 보인다. 고르고 나면 이 파일은 없앤다
export const draft = new URLSearchParams(location.search).get('art');
