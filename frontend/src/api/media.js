import request from './request'

// 获取媒体列表
export function getMedia(params = {}) {
  return request.get('/media', { params })
}

// 上传文件
export function uploadFile(file) {
  const formData = new FormData()
  formData.append('file', file)
  return request.post('/media/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

// 删除文件
export function deleteMedia(id) {
  return request.delete(`/media/${id}`)
}
